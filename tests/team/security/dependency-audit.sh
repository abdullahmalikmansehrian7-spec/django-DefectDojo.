#!/usr/bin/env bash
# Open-source dependency audit of the baseline commit.
#   Python: pip-audit against requirements.txt (resolved exactly as pinned), inside the
#           django container so the same Python version (3.14) is used.
#   JavaScript: npm audit for the UI components (components/package.json) - DefectDojo
#           vendors its front-end libraries through yarn there.
# Output: tests/team/reports/security/{pip-audit.json,pip-audit.md,npm-audit.json,packages-checked.txt}
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
OUT=tests/team/reports/security
mkdir -p "$OUT"

echo "[audit] python (pip-audit)"
# pip-audit exits 1 when it finds vulnerabilities - that is the evidence we want, so the
# exit code is recorded rather than treated as a script failure.
set +e
docker compose exec -T -e HOME=/tmp -e XDG_CACHE_HOME=/tmp/sqe-audit-cache -e PYTHONUSERBASE=/tmp/sqe-audit uwsgi bash -c "pip install --quiet --user pip-audit==2.9.0 && \
  python -m pip_audit --local --cache-dir /tmp/sqe-audit-cache --format json --progress-spinner off" > "$OUT/pip-audit.json"
echo "pip-audit exit code: $? (1 = vulnerabilities reported)" | tee "$OUT/pip-audit-exit.txt"
docker compose exec -T -e HOME=/tmp -e XDG_CACHE_HOME=/tmp/sqe-audit-cache -e PYTHONUSERBASE=/tmp/sqe-audit uwsgi bash -c "python -m pip_audit --local --cache-dir /tmp/sqe-audit-cache --format markdown --progress-spinner off" \
  > "$OUT/pip-audit.md"
set -e
python3 - "$OUT/pip-audit.json" > "$OUT/packages-checked.txt" <<'PY'
import json, sys
data = json.load(open(sys.argv[1]))
deps = data["dependencies"] if isinstance(data, dict) else data
print(f"{len(deps)} Python packages checked")
for d in sorted(deps, key=lambda d: d["name"].lower()):
    vulns = ", ".join(v["id"] for v in d.get("vulns", [])) or "-"
    print(f"{d['name']}=={d.get('version','?')}  vulns: {vulns}")
PY

echo "[audit] javascript (npm audit, components/)"
if [ -f components/package.json ]; then
  set +e
  ( cd components && npm install --package-lock-only --ignore-scripts --silent >/dev/null 2>&1
    npm audit --json > "../$OUT/npm-audit.json"
    echo "npm audit exit code: $? (non-zero = advisories reported)" > "../$OUT/npm-audit-exit.txt" )
  set -e
fi
head -5 "$OUT/packages-checked.txt"
echo "[audit] done -> $OUT"
