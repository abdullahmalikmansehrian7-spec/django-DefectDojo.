#!/usr/bin/env bash
# Run a command inside DefectDojo's django-unittests image with THIS checkout mounted at /app
# and a throw-away PostgreSQL, isolated from the running application stack (project sqe-unit).
# Usage: tests/team/run_in_container.sh tests/team/unit/run_unit.sh
#        tests/team/run_in_container.sh tests/team/mutation/run_mutation.sh
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
COMPOSE=(docker compose -p sqe-unit -f docker-compose.yml -f docker-compose.override.unit_tests_cicd.yml)
"${COMPOSE[@]}" build uwsgi
"${COMPOSE[@]}" up -d postgres
"${COMPOSE[@]}" run --rm --no-deps -T --entrypoint "" -e PYTHONWARNINGS=default \
  -e DD_DATABASE_HOST=postgres uwsgi bash -lc "cd /app && unset DD_DATABASE_URL DD_CELERY_BROKER_URL && bash $*"
