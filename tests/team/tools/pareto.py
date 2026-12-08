#!/usr/bin/env python3
"""Pareto chart of CONFIRMED defects/weaknesses by category.
Input CSV columns: id,category,confirmed (yes/no). Usage: pareto.py defects.csv out.png"""
import csv
import sys
from collections import Counter

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

rows = [r for r in csv.DictReader(open(sys.argv[1])) if r["confirmed"].strip().lower() == "yes"]
if not rows:
    sys.exit("no confirmed rows - mark confirmed=yes after the test run")
counts = Counter(r["category"] for r in rows).most_common()
labels, values = zip(*counts)
total = sum(values)
cum, acc = [], 0
for v in values:
    acc += v
    cum.append(100 * acc / total)
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
ax.bar(labels, values, color="#4c78a8")
ax.set_ylabel("confirmed items")
ax2 = ax.twinx()
ax2.plot(labels, cum, color="#e45756", marker="o")
ax2.axhline(80, color="#999", ls="--", lw=1)
ax2.set_ylim(0, 105)
ax2.set_ylabel("cumulative %")
ax.set_title(f"Pareto of {total} confirmed defects / weaknesses by category")
plt.setp(ax.get_xticklabels(), rotation=25, ha="right")
fig.tight_layout()
fig.savefig(sys.argv[2])
print("wrote", sys.argv[2], counts)
