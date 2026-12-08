#!/usr/bin/env bash
# Reset the synthetic data between runs: deletes every "SQE-" object, recreates the
# products/engagements/tests, rotates the three test users' API tokens and writes
# tests/team/setup/.seed.json (read by the API, E2E, k6 and ZAP scripts).
# Usage: tests/team/setup/reset.sh
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"

out=$(docker compose exec -T uwsgi python manage.py shell < tests/team/setup/seed.py)
line=$(printf '%s\n' "$out" | grep '^SEED_JSON=' | tail -1)
if [ -z "$line" ]; then
  echo "seed failed:" >&2
  printf '%s\n' "$out" >&2
  exit 1
fi
printf '%s\n' "${line#SEED_JSON=}" > tests/team/setup/.seed.json
echo "[reset] wrote tests/team/setup/.seed.json"
