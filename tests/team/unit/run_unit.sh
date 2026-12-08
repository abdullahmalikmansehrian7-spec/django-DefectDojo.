#!/usr/bin/env bash
# White-box unit + recovery tests with statement/branch coverage and the function-scoped
# 100 % gate. Runs INSIDE the django-unittests container from the repository root:
#   tests/team/run_in_container.sh tests/team/unit/run_unit.sh
set -euo pipefail
OUT=tests/team/reports
mkdir -p "$OUT"
export PYTHONWARNINGS=default            # the image sets "error"; third-party test tooling warns
python -m pip install --quiet --user -r tests/team/requirements-team.txt

python -m pytest -c tests/team/pytest.ini --rootdir . tests/team/unit tests/team/recovery \
  --cov=dojo.finding --cov=dojo.risk_acceptance --cov-branch \
  --cov-report=term --cov-report=xml:$OUT/coverage.xml --cov-report=json:$OUT/coverage.json \
  --cov-report=html:$OUT/coverage-html \
  --junitxml=$OUT/unit-junit.xml --reuse-db

# gate: 100 % statement AND branch coverage of the business-logic functions (justified gaps listed)
python tests/team/tools/function_coverage.py $OUT/coverage.json \
  --scope tests/team/tools/coverage_scope.yaml \
  --fail-under-statements 100 --fail-under-branches 100 \
  --markdown $OUT/unit-function-coverage.md
