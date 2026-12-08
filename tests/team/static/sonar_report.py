#!/usr/bin/env python3
"""Turn the exported SonarQube measures into the Markdown tables used in the report."""
import json
import sys
from pathlib import Path

out = Path(sys.argv[1] if len(sys.argv) > 1 else "tests/team/reports/sonar")
RATING = {"1.0": "A", "2.0": "B", "3.0": "C", "4.0": "D", "5.0": "E"}


def measures(path):
    data = json.loads(path.read_text())
    return {m["metric"]: m.get("value") for m in data["component"].get("measures", [])}


proj = measures(out / "measures.json")
print("## Project measures\n\n| Metric | Value |\n|---|---|")
for k in sorted(proj):
    v = proj[k]
    if k.endswith("_rating"):
        v = f"{RATING.get(v, v)} ({v})"
    if k == "sqale_index":
        v = f"{v} min (~{int(v) / 480:.1f} person-days)"
    print(f"| {k} | {v} |")

print("\n## Files containing the business logic\n\n| File | ncloc | complexity | cognitive | smells | bugs | dup % | coverage % |\n|---|---:|---:|---:|---:|---:|---:|---:|")
for f in sorted(out.glob("measures-dojo_*.json")):
    m = measures(f)
    name = f.stem.removeprefix("measures-").replace("_", "/", 2)
    print(f"| {name} | {m.get('ncloc')} | {m.get('complexity')} | {m.get('cognitive_complexity')} | "
          f"{m.get('code_smells')} | {m.get('bugs')} | {m.get('duplicated_lines_density')} | {m.get('coverage')} |")

fc = out / "function-complexity-services.json"
if fc.exists():
    issues = json.loads(fc.read_text()).get("issues", [])
    print("\n## Function complexity issues (python:FunctionComplexity)\n")
    for i in issues:
        print(f"- line {i.get('line')}: {i.get('message')}")

qg = json.loads((out / "quality-gate.json").read_text())["projectStatus"]
print(f"\n## Quality gate: **{qg['status']}**\n\n| Metric | Comparator | Threshold | Actual | Status |\n|---|---|---|---|---|")
for c in qg.get("conditions", []):
    print(f"| {c['metricKey']} | {c['comparator']} | {c['errorThreshold']} | {c.get('actualValue')} | {c['status']} |")
