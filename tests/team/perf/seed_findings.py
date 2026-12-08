#!/usr/bin/env python3
"""Create N synthetic open findings in the ra_on test through the API (perf baseline data)."""
import json
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[3]
seed = json.loads((ROOT / "tests/team/setup/.seed.json").read_text())
n = int(sys.argv[1]) if len(sys.argv) > 1 else 50
s = requests.Session()
s.headers["Authorization"] = f"Token {seed['users']['staff']['token']}"
for i in range(n):
    r = s.post("http://localhost:8080/api/v2/findings/", json={
        "test": seed["products"]["ra_on"]["test"], "title": f"PERF FINDING {i:03d}", "severity": "Medium",
        "numerical_severity": "S2", "description": "synthetic perf data", "active": True, "verified": False,
        "found_by": [seed["test_type_id"]]}, timeout=30)
    r.raise_for_status()
print(f"seeded {n} findings")
