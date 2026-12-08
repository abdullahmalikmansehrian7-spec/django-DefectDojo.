#!/usr/bin/env bash
# White-box unit + recovery tests with statement/branch coverage and the function-scoped
# 100 % gate. Runs INSIDE the django-unittests container from the repository root:
#   tests/team/run_in_container.sh tests/team/unit/run_unit.sh
set -euo pipefail
OUT=tests/team/reports
mkdir -p "$OUT"
export PYTHONWARNINGS=default            # the image sets "error"; third-party test tooling warns
export PYTHONUSERBASE=/tmp/sqe-python-user
export PATH="$PYTHONUSERBASE/bin:$PATH"
python -m pip install --quiet --user pytest==8.4.2 pytest-django==4.11.1 pytest-cov==7.0.0 'coverage[toml]==7.10.7' requests==2.32.5 PyYAML==6.0.3
python -m pip freeze > "$OUT/unit-tool-versions.txt"
set +e

python -m pytest -c tests/team/pytest.ini --rootdir . tests/team/unit tests/team/recovery \
  --cov=dojo.finding --cov=dojo.risk_acceptance --cov-branch \
  --cov-report=term --cov-report=xml:$OUT/coverage.xml --cov-report=json:$OUT/coverage.json \
  --cov-report=html:$OUT/coverage-html \
  --junitxml=$OUT/unit-junit.xml --reuse-db

pytest_rc=$?
set -e
# gate: 100 % statement AND branch coverage of the business-logic functions (justified gaps listed)
if [ ! -s "$OUT/coverage.json" ]; then exit 1; fi
set +e
python tests/team/tools/function_coverage.py $OUT/coverage.json \
  --scope tests/team/tools/coverage_scope.yaml \
  --fail-under-statements 100 --fail-under-branches 100 \
  --markdown $OUT/unit-function-coverage.md

coverage_rc=$?
set -e
if [ "$pytest_rc" -ne 0 ] || [ "$coverage_rc" -ne 0 ]; then exit 1; fi
