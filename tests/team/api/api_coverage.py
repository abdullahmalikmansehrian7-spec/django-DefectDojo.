"""
Black-box API coverage criteria measured against the OpenAPI spec
(after Martin-Lopez, Segura & Ruiz-Cortes, "Test coverage criteria for RESTful web APIs", 2019):

  1. Path coverage                 - every path in the spec was requested
  2. Operation coverage            - every (method, path) was requested
  3. Parameter coverage            - every query/path parameter was sent at least once
  4. Parameter value coverage      - every enum / boolean value of every parameter and body field was sent
  5. Request content-type coverage - every request media type was used
  6. Status-code class coverage    - every operation returned both a 2xx and a 4xx
  7. Status-code coverage          - every status code documented for an operation was observed
  8. Response body property coverage - every documented response property was observed

The recorder is fed by ApiClient in conftest.py and writes JSON + Markdown at session end.
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

import yaml


def _resolve(spec, node):
    while isinstance(node, dict) and "$ref" in node:
        target = spec
        for part in node["$ref"][2:].split("/"):
            target = target[part]
        node = {**target, **{k: v for k, v in node.items() if k != "$ref"}}
    return node


class CoverageRecorder:
    def __init__(self, spec_path: Path):
        self.spec = yaml.safe_load(Path(spec_path).read_text())
        self.ops = {}   # (METHOD, template) -> op
        self.patterns = []
        for template, item in self.spec["paths"].items():
            regex = "^" + re.sub(r"\{[^/]+\}", r"[^/]+", template) + "$"
            self.patterns.append((re.compile(regex), template))
            for method, op in item.items():
                if method in ("get", "post", "put", "patch", "delete"):
                    op = dict(op)
                    op["parameters"] = item.get("parameters", []) + op.get("parameters", [])
                    self.ops[(method.upper(), template)] = op
        self.calls = []

    def template_for(self, path):
        clean = path.split("?")[0]
        for regex, template in self.patterns:
            if regex.match(clean):
                return template
        return None

    def record(self, method, path, params, body, resp):
        template = self.template_for(path)
        if template is None:
            return
        props = set()
        try:
            payload = resp.json()
            if isinstance(payload, dict):
                props = set(payload)
                if "results" in payload and payload["results"]:
                    props |= {f"results[].{k}" for k in payload["results"][0]}
        except ValueError:
            pass
        self.calls.append({
            "method": method.upper(), "template": template, "status": resp.status_code,
            "params": {k: v for k, v in params.items()},
            "path_params": "{" in template,
            "body": body if isinstance(body, dict) else {},
            "content_type": "application/json" if body is not None else None,
            "response_props": sorted(props),
        })

    # ------------------------------------------------------------------ evaluation
    def evaluate(self):
        res = {}
        seen_ops = {(c["method"], c["template"]) for c in self.calls}
        paths = set(self.spec["paths"])
        res["path"] = (len({t for _, t in seen_ops} & paths), len(paths), sorted(paths - {t for _, t in seen_ops}))
        res["operation"] = (len(seen_ops & set(self.ops)), len(self.ops), sorted(map(str, set(self.ops) - seen_ops)))

        p_total, p_hit, p_miss = 0, 0, []
        v_total, v_hit, v_miss = 0, 0, []
        s_total, s_hit, s_miss = 0, 0, []
        cls_total, cls_hit, cls_miss = 0, 0, []
        r_total, r_hit, r_miss = 0, 0, []
        ct_total, ct_hit, ct_miss = 0, 0, []
        for key, op in self.ops.items():
            calls = [c for c in self.calls if (c["method"], c["template"]) == key]
            for prm in op["parameters"]:
                prm = _resolve(self.spec, prm)
                p_total += 1
                sent = any(prm["name"] in c["params"] for c in calls) if prm["in"] == "query" else bool(calls)
                p_hit += sent
                if not sent:
                    p_miss.append(f"{key[0]} {key[1]} ?{prm['name']}")
                for val in _domain(_resolve(self.spec, prm["schema"])):
                    v_total += 1
                    ok = any(str(c["params"].get(prm["name"])).lower() == str(val).lower() for c in calls)
                    v_hit += ok
                    if not ok:
                        v_miss.append(f"{key[0]} {key[1]} ?{prm['name']}={val}")
            body = op.get("requestBody", {}).get("content", {})
            for media, media_obj in body.items():
                ct_total += 1
                used = any(c["content_type"] == media for c in calls)
                ct_hit += used
                if not used:
                    ct_miss.append(f"{key[0]} {key[1]} {media}")
                schema = _resolve(self.spec, media_obj["schema"])
                for name, prop in schema.get("properties", {}).items():
                    for val in _domain(_resolve(self.spec, prop)):
                        v_total += 1
                        ok = any(c["body"].get(name) == val for c in calls)
                        v_hit += ok
                        if not ok:
                            v_miss.append(f"{key[0]} {key[1]} body.{name}={val}")
            documented = set(op.get("responses", {}))
            observed = {str(c["status"]) for c in calls}
            for code in documented:
                s_total += 1
                s_hit += code in observed
                if code not in observed:
                    s_miss.append(f"{key[0]} {key[1]} -> {code}")
            for klass in ("2", "4"):
                if any(code.startswith(klass) for code in documented):
                    cls_total += 1
                    ok = any(code.startswith(klass) for code in observed)
                    cls_hit += ok
                    if not ok:
                        cls_miss.append(f"{key[0]} {key[1]} {klass}xx")
            ok_resp = op.get("responses", {}).get("200") or op.get("responses", {}).get("201")
            if ok_resp and "content" in ok_resp:
                schema = _resolve(self.spec, ok_resp["content"]["application/json"]["schema"])
                expected = set(schema.get("properties", {}))
                if "results" in expected:
                    item = _resolve(self.spec, schema["properties"]["results"]["items"])
                    expected |= {f"results[].{k}" for k in item.get("properties", {})}
                got = set().union(*[set(c["response_props"]) for c in calls if c["status"] < 300]) if calls else set()
                for prop in expected:
                    r_total += 1
                    r_hit += prop in got
                    if prop not in got:
                        r_miss.append(f"{key[0]} {key[1]} .{prop}")
        res["parameter"] = (p_hit, p_total, p_miss)
        res["parameter_value"] = (v_hit, v_total, v_miss)
        res["content_type"] = (ct_hit, ct_total, ct_miss)
        res["status_code_class"] = (cls_hit, cls_total, cls_miss)
        res["status_code"] = (s_hit, s_total, s_miss)
        res["response_property"] = (r_hit, r_total, r_miss)
        return res

    def write(self, json_path: Path, md_path: Path):
        res = self.evaluate()
        json_path.write_text(json.dumps({"criteria": res, "calls": len(self.calls)}, indent=2))
        rows = ["| Criterion | Covered | Total | % | Not covered |", "|---|---:|---:|---:|---|"]
        for name, (hit, total, miss) in res.items():
            pct = 100.0 * hit / total if total else 100.0
            rows.append(f"| {name} | {hit} | {total} | {pct:.1f} | {'; '.join(miss[:8]) or '-'}{' ...' if len(miss) > 8 else ''} |")
        md_path.write_text(f"# API coverage ({len(self.calls)} recorded requests)\n\n" + "\n".join(rows) + "\n")


def _domain(schema):
    """Finite value domain of a schema (enum values or booleans); empty for open domains."""
    if "enum" in schema:
        return list(schema["enum"])
    if schema.get("type") == "boolean":
        return [True, False]
    return []
