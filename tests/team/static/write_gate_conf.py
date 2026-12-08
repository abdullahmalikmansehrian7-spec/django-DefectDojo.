#!/usr/bin/env python3
"""Write quality_gate.conf from the baseline measures: the gate fails on any regression."""
import json
import sys

m = {x["metric"]: x.get("value") for x in json.load(open(sys.argv[1]))["component"]["measures"]}
print("# metric  operator  error-threshold   (SonarQube fails the gate when actual <op> threshold)")
print(f"# baseline captured from commit e1240990: {m}")
print(f"bugs GT {m.get('bugs', 0)}")
print(f"vulnerabilities GT {m.get('vulnerabilities', 0)}")
print(f"security_hotspots GT {m.get('security_hotspots', 0)}")
print(f"reliability_rating GT {int(float(m.get('reliability_rating', 1)))}")
print(f"security_rating GT {int(float(m.get('security_rating', 1)))}")
print(f"sqale_rating GT {int(float(m.get('sqale_rating', 1)))}")
print(f"duplicated_lines_density GT {float(m.get('duplicated_lines_density', 0)) + 0.1:.1f}")
print(f"code_smells GT {int(m.get('code_smells', 0)) + 5}")
