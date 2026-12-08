#!/usr/bin/env bash
# Record the exact tool versions used for a run (paste the output into the report).
# Usage: tests/team/setup/versions.sh > tests/team/reports/tool-versions.txt
cd "$(git rev-parse --show-toplevel)" || exit 1
echo "date: $(date -Iseconds)"
echo "host: $(uname -srm)"
echo "baseline commit (upstream): e124099062ddb7fc91d2121071cac15875eace69 (DefectDojo 3.5.400)"
echo "HEAD: $(git rev-parse HEAD)"
echo "docker: $(docker --version)"
echo "docker compose: $(docker compose version --short)"
echo "node: $(node --version 2>/dev/null)"
echo "k6: $(k6 version 2>/dev/null | head -1)"
echo "lighthouse: $(npx --no-install lighthouse --version 2>/dev/null)"
echo "playwright: $(cd tests/team/e2e && npx --no-install playwright --version 2>/dev/null)"
echo "--- inside uwsgi container ---"
docker compose exec -T uwsgi bash -c 'python --version; python -m pip freeze 2>/dev/null | grep -i -E "^(django|djangorestframework|pytest|pytest-django|pytest-cov|coverage|mutmut|requests|pip-audit)=="'
