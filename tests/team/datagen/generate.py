#!/usr/bin/env python3
"""
OpenAPI-driven test data generator (equivalence partitioning + 3-point BVA).

Reads an OpenAPI 3 spec and, for every operation, produces:
  * a base payload that is valid for every field (one-factor-at-a-time baseline),
  * one test case per equivalence class (EP) and per boundary point (BVA), each case
    changing exactly ONE field of the base payload ("one invalid value per test").

Supported schema keywords: type (string, integer, number, boolean, array), enum,
minLength/maxLength, minimum/maximum (+exclusiveMinimum/Maximum), nullable, format
(date, date-time), required, default, and the extensions
  x-bva-step            smallest meaningful step for "just below/above" (numbers)
  x-ref                 value is a foreign key resolved at run time from the seed file
  x-invalid-expected    what the server does with an invalid value when it does NOT reject it:
                        "fallback" (ignored, default behaviour used) or "empty" (filter
                        applied literally, empty result); default "invalid" (rejected)
  x-rule                business rule id, copied to the case for traceability

Usage:
  python tests/team/datagen/generate.py tests/team/datagen/openapi/findings-api.yaml \
      -o tests/team/datagen/generated/test_data.json --markdown tests/team/datagen/generated/summary.md

The API tests (tests/team/api) read ONLY the JSON this script writes.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from decimal import Decimal
from pathlib import Path

import yaml

MISSING = "__MISSING__"
VALID, INVALID, FALLBACK, EMPTY, NOT_FOUND = "valid", "invalid", "fallback", "empty", "not_found"


def resolve(spec: dict, node: dict) -> dict:
    """Resolve local $ref recursively (enough for this spec style)."""
    while isinstance(node, dict) and "$ref" in node:
        ref = node["$ref"]
        assert ref.startswith("#/"), f"only local refs supported: {ref}"
        target = spec
        for part in ref[2:].split("/"):
            target = target[part]
        extra = {k: v for k, v in node.items() if k != "$ref"}
        node = {**target, **extra}
    return node


def _num(x):
    """Round float arithmetic to the step's precision so 10.0 + 0.1 == 10.1, not 10.099999."""
    return float(Decimal(str(x)).normalize()) if isinstance(x, float) else x


def ref_placeholder(schema):
    return "{{" + schema["x-ref"] + "}}"


def typical_value(schema: dict):
    """A representative valid value from the middle of the valid partition."""
    if "x-ref" in schema:
        return ref_placeholder(schema)
    if "enum" in schema:
        return schema["enum"][len(schema["enum"]) // 2]
    t = schema.get("type")
    if t == "string":
        fmt = schema.get("format")
        if fmt == "date":
            return "2026-11-15"
        if fmt == "date-time":
            return "2026-11-15T10:30:00Z"
        lo = schema.get("minLength", 1)
        hi = schema.get("maxLength", max(lo, 1) + 20)
        n = max(lo, min(hi, (lo + hi) // 2 if hi < 64 else 24))
        return ("SQE generated value " * 40)[:n].ljust(n, "x")
    if t == "integer":
        lo, hi = schema.get("minimum"), schema.get("maximum")
        if lo is not None and hi is not None:
            return int((lo + hi) // 2) if hi - lo < 10**6 else int(lo) + 1000 if lo > -10**6 else 1000
        if lo is not None:
            return int(lo) + 1
        return 1000
    if t == "number":
        lo, hi = schema.get("minimum", 0.0), schema.get("maximum", lo_default(schema))
        return _num(round((lo + hi) / 2, 2))
    if t == "boolean":
        return schema.get("default", False)
    if t == "array":
        item = schema.get("items", {})
        return [typical_value(item)] if "x-ref" in item else []
    raise ValueError(f"unsupported schema {schema}")


def lo_default(schema):
    return schema.get("minimum", 0.0) + 100.0


def string_of(n: int) -> str:
    return ("B" * n)


def cases_for_field(name: str, schema: dict, required: bool, location: str = "body") -> list[dict]:
    """EP classes and 3-point BVA values for one field."""
    out = []
    rule = schema.get("x-rule")
    bad = schema.get("x-invalid-expected", NOT_FOUND if location == "path" else INVALID)
    lenient = bad != INVALID

    def add(technique, partition, value, expected, note=""):
        out.append({"field": name, "technique": technique, "partition": partition,
                    "value": value, "expected": expected, "rule": rule, "note": note})

    # --- presence / null partitions (EP) ---------------------------------------------
    if location != "path":
        if required:
            add("EP", "missing (required)", MISSING, INVALID)
        else:
            add("EP", "absent (optional)", MISSING, VALID)
    if location == "body":   # a query string or path has no JSON null
        if schema.get("nullable"):
            add("EP", "null (nullable)", None, VALID)
        elif not lenient and schema.get("type") not in ("array",):
            add("EP", "null (not nullable)", None, INVALID)

    t = schema.get("type")
    if "x-ref" in schema:
        add("EP", f"existing {schema['x-ref']} id", ref_placeholder(schema), VALID)
        add("EP", f"non-existent {schema['x-ref']} id", 999999999, bad)
        add("EP", "wrong type (text)", "abc", bad)
        return out

    if "enum" in schema:
        for v in schema["enum"]:
            add("EP", f"enum value {v}", v, VALID)
        add("EP", "enum: wrong letter case", schema["enum"][0].lower(), bad)
        add("EP", "enum: unknown value", "Severe", bad)
        # django-filter skips empty query values, so "" in a query string means "no filter"
        add("EP", "enum: empty string", "", FALLBACK if location == "query" else bad)
        return out

    if t == "boolean":
        add("EP", "true", True, VALID)
        add("EP", "false", False, VALID)
        add("EP", "wrong type (unparseable text)", "maybe", bad)
        return out

    if t == "array":
        item = schema.get("items", {})
        add("EP", "empty list", [], VALID)
        if "x-ref" in item:
            add("EP", f"list with existing {item['x-ref']} id", [ref_placeholder(item)], VALID)
            add("EP", f"list with non-existent {item['x-ref']} id", [999999999], INVALID)
        add("EP", "wrong type (scalar text)", "notalist", INVALID)
        return out

    if t == "string":
        fmt = schema.get("format")
        if fmt in ("date", "date-time"):
            add("EP", f"valid {fmt}", typical_value(schema), VALID)
            add("EP", f"invalid {fmt} (month 13)", "2026-13-45" if fmt == "date" else "2026-13-45T25:00:00Z", INVALID)
            return out
        add("EP", "typical text", typical_value(schema), VALID)
        add("EP", "wrong type (object)", {"x": 1}, INVALID)
        lo, hi = schema.get("minLength"), schema.get("maxLength")
        if lo is not None:
            for n, label in ((lo - 1, "just below minLength"), (lo, "at minLength"), (lo + 1, "just above minLength")):
                if n >= 0:
                    add("BVA", f"{label} (len {n})", string_of(n), VALID if n >= lo else INVALID)
        if hi is not None:
            for n, label in ((hi - 1, "just below maxLength"), (hi, "at maxLength"), (hi + 1, "just above maxLength")):
                add("BVA", f"{label} (len {n})", string_of(n), VALID if n <= hi else INVALID)
            add("EP", "far above maxLength", string_of(hi * 4), INVALID)
        return out

    if t in ("integer", "number"):
        step = 1 if t == "integer" else schema.get("x-bva-step", 0.01)
        lo, hi = schema.get("minimum"), schema.get("maximum")
        add("EP", "typical value", typical_value(schema), VALID)
        add("EP", "wrong type (text)", "abc", bad)
        for bound, kind in ((lo, "minimum"), (hi, "maximum")):
            if bound is None:
                continue
            excl = schema.get(f"exclusive{kind.capitalize()}", False)
            for delta, label in ((-step, "just below"), (0, "at"), (step, "just above")):
                v = _num(bound + delta) if t == "number" else int(bound + delta)
                if kind == "minimum":
                    ok = v > bound if excl else v >= bound
                else:
                    ok = v < bound if excl else v <= bound
                add("BVA", f"{label} {kind} ({v})", v, VALID if ok else bad)
        if lo is not None:
            add("EP", "far below minimum", _num(lo - 1000 * step) if t == "number" else int(lo - 1000), bad)
        if hi is not None:
            add("EP", "far above maximum", _num(hi + 1000 * step) if t == "number" else int(hi + 1000), bad)
        return out

    raise ValueError(f"{name}: unsupported schema {schema}")


def operation_cases(spec: dict, path: str, method: str, op: dict) -> dict:
    result = {"path": path, "method": method.upper(), "base": {}, "query_base": {}, "cases": []}
    # request body
    body = op.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema")
    if body:
        schema = resolve(spec, body)
        required = set(schema.get("required", []))
        props = {k: resolve(spec, v) for k, v in schema.get("properties", {}).items()}
        base = {k: base_value(k, v) for k, v in props.items() if k in required}
        result["base"] = base
        for name, prop in props.items():
            for c in cases_for_field(name, prop, name in required, "body"):
                c["location"] = "body"
                result["cases"].append(c)
    # query and path parameters
    for param in op.get("parameters", []):
        param = resolve(spec, param)
        if param.get("in") not in ("query", "path"):
            continue
        pschema = resolve(spec, param["schema"])
        for c in cases_for_field(param["name"], pschema, param.get("required", False), param["in"]):
            c["location"] = param["in"]
            result["cases"].append(c)
    for i, c in enumerate(result["cases"], 1):
        c["id"] = f"{op['operationId']}-{c['location']}-{c['field']}-{i:03d}"
    return result


def base_value(name, schema):
    """Base values are chosen so that every single-field change in the EP/BVA set stays
    independent of the multi-field business rules (BR2/BR3 are tested by decision tables):
    the base finding is inactive and unverified."""
    if schema.get("type") == "boolean":
        return False
    return typical_value(schema)


def generate(spec_path: Path) -> dict:
    raw = spec_path.read_bytes()
    spec = yaml.safe_load(raw)
    out = {
        "spec": {"file": spec_path.name, "title": spec["info"]["title"], "version": spec["info"]["version"],
                 "sha256": hashlib.sha256(raw).hexdigest()},
        "generator": "tests/team/datagen/generate.py v1",
        "operations": {},
    }
    for path, item in spec["paths"].items():
        shared = item.get("parameters", [])
        for method, op in item.items():
            if method not in ("get", "post", "put", "patch", "delete"):
                continue
            op = copy.deepcopy(op)
            op["parameters"] = shared + op.get("parameters", [])
            out["operations"][op["operationId"]] = operation_cases(spec, path, method, op)
    counts = {"EP": 0, "BVA": 0, VALID: 0, INVALID: 0, FALLBACK: 0, EMPTY: 0, NOT_FOUND: 0}
    for op in out["operations"].values():
        for c in op["cases"]:
            counts[c["technique"]] += 1
            counts[c["expected"]] += 1
    out["summary"] = counts
    return out


def to_markdown(data: dict) -> str:
    lines = [f"# Generated test data - {data['spec']['title']} {data['spec']['version']}",
             f"spec sha256 `{data['spec']['sha256'][:16]}...`; totals: {data['summary']}", ""]
    for op_id, op in data["operations"].items():
        if not op["cases"]:
            continue
        lines += [f"## {op['method']} {op['path']} ({op_id})", "",
                  "| Case | Field | Technique | Partition / boundary | Value | Expected | Rule |",
                  "|---|---|---|---|---|---|---|"]
        for c in op["cases"]:
            v = c["value"]
            shown = (f"str(len={len(v)})" if isinstance(v, str) and len(v) > 24 else json.dumps(v))
            lines.append(f"| {c['id']} | {c['field']} | {c['technique']} | {c['partition']} | {shown} | "
                         f"{c['expected']} | {c['rule'] or ''} |")
        lines.append("")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("spec", type=Path)
    ap.add_argument("-o", "--output", type=Path, required=True)
    ap.add_argument("--markdown", type=Path)
    args = ap.parse_args(argv)
    data = generate(args.spec)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, indent=2, sort_keys=False) + "\n")
    if args.markdown:
        args.markdown.write_text(to_markdown(data))
    print(f"wrote {args.output}: {data['summary']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
