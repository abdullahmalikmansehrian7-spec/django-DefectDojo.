#!/usr/bin/env python3
"""Summarise a ZAP JSON report as a Markdown table (one row per alert type)."""
import json
import sys

RISK = {"3": "High", "2": "Medium", "1": "Low", "0": "Informational"}


def main(path):
    data = json.load(open(path))
    rows = []
    for site in data.get("site", []):
        for a in site.get("alerts", []):
            uris = sorted({i.get("uri", "") for i in a.get("instances", [])})
            rows.append((int(a.get("riskcode", 0)), a.get("pluginid"), a.get("alert") or a.get("name"),
                         RISK.get(str(a.get("riskcode")), "?"), a.get("confidence", ""), len(uris),
                         uris[0] if uris else "", a.get("cweid", ""), a.get("solution", "")[:160]))
    rows.sort(key=lambda r: (-r[0], r[2]))
    print("| Plugin | Alert | Risk | Confidence | URLs | Example URL | CWE | ZAP solution (abridged) |")
    print("|---|---|---|---|---:|---|---|---|")
    for _, pid, name, risk, conf, n, uri, cwe, sol in rows:
        sol = " ".join(sol.replace("<p>", " ").replace("</p>", " ").split())
        print(f"| {pid} | {name} | {risk} | {conf} | {n} | {uri} | {cwe} | {sol} |")
    print(f"\n{len(rows)} alert types (passive scan only).")


if __name__ == "__main__":
    main(sys.argv[1])
