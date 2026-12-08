#!/usr/bin/env bash
# Mutation testing of the business-rule module (run inside the django-unittests container,
# from the repository root - see tests/team/README.md and the CI workflow).
#   1. mutmut (generic operators) on dojo/finding/services.py
#   2. custom business-rule operators (BRM1-BRM4) on the rule functions
#   3. combined score + gate
# Thresholds are justified in docs/sqe/13_ci_quality_gate.md.
set -euo pipefail
OUT=tests/team/reports/mutation
mkdir -p "$OUT"
MUTMUT_GATE="${MUTMUT_GATE:-80}"
CUSTOM_GATE="${CUSTOM_GATE:-90}"
export PYTHONWARNINGS=default

export PYTHONUSERBASE=/tmp/sqe-python-user
export PATH="$PYTHONUSERBASE/bin:$PATH"
python -m pip install --quiet --user pytest==8.4.2 pytest-django==4.11.1 pytest-cov==7.0.0 'coverage[toml]==7.10.7' requests==2.32.5 PyYAML==6.0.3
# Install mutmut separately to avoid blocking the unit suite on a transitive native build.
set +e
python -m pip install --user --only-binary=:all: mutmut > "$OUT/mutmut-install.log" 2>&1
install_rc=$?
set -e
python -m pip freeze > "$OUT/mutation-tool-versions.txt"
if [ "$install_rc" -eq 0 ]; then
export PATH="$PYTHONUSERBASE/bin:$PATH"
echo "[mutation] mutmut run"
# mutmut exits non-zero when mutants survive; survivors are judged by the score gate below,
# so the exit code is captured explicitly instead of being ignored.
set +e
mutmut run > "$OUT/mutmut-run.log" 2>&1
run_rc=$?
echo "mutmut run exit code: $run_rc" >> "$OUT/mutmut-run.log"
mutmut results --all true > "$OUT/mutmut-results.txt" 2>&1
set +e
python3 - "$OUT/mutmut-results.txt" "$MUTMUT_GATE" > "$OUT/mutmut-score.txt" <<'PY'
import re, sys
text = open(sys.argv[1]).read()
counts = {}
for status in re.findall(r":\s*(killed|survived|timeout|suspicious|no tests|skipped|segfault)\b", text):
    counts[status] = counts.get(status, 0) + 1
killed = counts.get("killed", 0)
scored = sum(counts.values())
score = 100.0 * killed / scored if scored else 0.0
print(f"mutmut: {counts} -> score {score:.1f}% (gate {sys.argv[2]}%)")
sys.exit(0 if scored and score >= float(sys.argv[2]) and not any(counts.get(s, 0) for s in ("timeout", "segfault", "suspicious", "skipped")) else 1)
PY
mutmut_rc=$?
set -e
cat "$OUT/mutmut-score.txt"
else
  mutmut_rc=1
  echo "mutmut installation failed; see mutmut-install.log" >&2
fi

echo "[mutation] custom business-rule operators"
set +e
python tests/team/mutation/run_custom_mutants.py --config tests/team/mutation/custom_mutation.yaml --out "$OUT/custom"
custom_rc=$?
set -e

if [ "$mutmut_rc" -ne 0 ] || [ "$custom_rc" -ne 0 ]; then
  echo "[mutation] GATE FAILED (mutmut rc=$mutmut_rc, custom rc=$custom_rc)"
  exit 1
fi
echo "[mutation] gate passed"
