#!/usr/bin/env python3
"""Table of the four k6 runs against the targets (reads <label>-summary.json files)."""
import json
import sys
from pathlib import Path

out = Path(sys.argv[1] if len(sys.argv) > 1 else "tests/team/reports/perf")
rows = []
for f in sorted(out.glob("vu*-run*-summary.json")):
    s = json.loads(f.read_text())
    p95_ok = s["p95_ms"] <= s["p95_limit_ms"]
    fail_ok = s["unexpected_failure_pct"] < 1.0
    rows.append(f"| {s['label']} | {s['vus']} | {s['p95_ms']:.0f} | <= {s['p95_limit_ms']} | {s['rps']:.1f} | "
                f"{s['unexpected_failure_pct']:.2f} | < 1.00 | {'PASS' if p95_ok and fail_ok else 'FAIL'} |")
print("| Run | VUs | p95 (ms) | p95 target | req/s | unexpected failures % | failure target | Verdict |")
print("|---|---:|---:|---|---:|---:|---|---|")
print("\n".join(rows) if rows else "| (no runs found) | | | | | | | |")
