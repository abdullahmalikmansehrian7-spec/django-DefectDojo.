#!/usr/bin/env python3
"""Show how regenerated test data differs from the baseline data.

Cases are matched on (operation, location, field, partition label). Reports cases that
were added, removed, or whose value / expected outcome changed.

With --old-spec, every regenerated value is also judged against the OLD constraints;
values on which the old and new specs disagree are the cases that will now fail against
a server that still implements the old rule ("expectation flips").

Usage: python diff_generated.py BASELINE.json UPDATED.json [--old-spec SPEC] [--markdown OUT.md]
"""
import argparse
import json
import sys
from pathlib import Path

import yaml

from generate import resolve


def index(data):
    out = {}
    for op_id, op in data["operations"].items():
        for c in op["cases"]:
            key = (op_id, c["location"], c["field"], c["technique"], _norm(c["partition"]))
            out[key] = c
    return out


def _norm(label):
    # "at maxLength (len 511)" and "at maxLength (len 255)" are the same boundary point
    return label.split(" (")[0]


def short(v):
    if isinstance(v, str) and len(v) > 20:
        return f"str(len={len(v)})"
    return json.dumps(v)


def judge(schema, value):
    """Minimal validity check of one value against one field schema (old spec)."""
    if "x-ref" in schema or schema.get("format"):
        return None   # foreign keys and formats are not judged here
    if value is None:
        return bool(schema.get("nullable"))
    t = schema.get("type")
    if "enum" in schema:
        return value in schema["enum"]
    if t == "string" and isinstance(value, str):
        return schema.get("minLength", 0) <= len(value) <= schema.get("maxLength", 10**9)
    if t in ("number", "integer") and isinstance(value, (int, float)) and not isinstance(value, bool):
        return schema.get("minimum", -10**18) <= value <= schema.get("maximum", 10**18)
    return None   # not judged


def old_schema(spec, op_id, field):
    for item in spec["paths"].values():
        for op in item.values():
            if isinstance(op, dict) and op.get("operationId") == op_id:
                body = op.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema")
                if body:
                    return resolve(spec, resolve(spec, body).get("properties", {}).get(field, {}))
    return None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("baseline", type=Path)
    ap.add_argument("updated", type=Path)
    ap.add_argument("--markdown", type=Path)
    ap.add_argument("--old-spec", type=Path)
    a = ap.parse_args(argv)
    old, new = json.loads(a.baseline.read_text()), json.loads(a.updated.read_text())
    io, inew = index(old), index(new)
    rows = []
    for key in sorted(set(io) | set(inew)):
        o, n = io.get(key), inew.get(key)
        if o and not n:
            rows.append((key, "removed", short(o["value"]), "", o["expected"], ""))
        elif n and not o:
            rows.append((key, "added", "", short(n["value"]), "", n["expected"]))
        elif o["value"] != n["value"] or o["expected"] != n["expected"]:
            rows.append((key, "changed", short(o["value"]), short(n["value"]), o["expected"], n["expected"]))
    lines = [f"spec {old['spec']['version']} ({old['spec']['sha256'][:12]}) -> "
             f"{new['spec']['version']} ({new['spec']['sha256'][:12]})",
             f"cases: {sum(len(o['cases']) for o in old['operations'].values())} -> "
             f"{sum(len(o['cases']) for o in new['operations'].values())}; differences: {len(rows)}", "",
             "| Operation | Field | Technique | Boundary / class | Change | Old value | New value | Old expected | New expected |",
             "|---|---|---|---|---|---|---|---|---|"]
    for (op, _loc, field, tech, part), kind, ov, nv, oe, ne in rows:
        flag = " **(flips)**" if oe and ne and oe != ne else ""
        lines.append(f"| {op} | {field} | {tech} | {part} | {kind} | {ov} | {nv} | {oe} | {ne}{flag} |")
    if a.old_spec:
        spec = yaml.safe_load(a.old_spec.read_text())
        lines += ["", "### Expectation flips against a server that still implements the old spec", "",
                  "| Case (new data) | Field | Value | Old spec says | New spec says |", "|---|---|---|---|---|"]
        for op_id, op in new["operations"].items():
            for c in op["cases"]:
                if c["location"] != "body" or c["value"] == "__MISSING__":
                    continue
                sch = old_schema(spec, op_id, c["field"])
                verdict = judge(sch, c["value"]) if sch else None
                if verdict is None:
                    continue
                old_exp = "valid" if verdict else "invalid"
                if old_exp != c["expected"] and c["expected"] in ("valid", "invalid"):
                    lines.append(f"| {c['id']} | {c['field']} | {short(c['value'])} | {old_exp} | {c['expected']} |")
    text = "\n".join(lines) + "\n"
    print(text)
    if a.markdown:
        a.markdown.write_text(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
