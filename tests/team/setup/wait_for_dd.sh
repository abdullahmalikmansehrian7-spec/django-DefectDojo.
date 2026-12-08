#!/usr/bin/env bash
# Poll the login page until DefectDojo answers 200 or the timeout (seconds) runs out.
set -euo pipefail
URL="${1:-http://localhost:8080}"
TIMEOUT="${2:-600}"
end=$((SECONDS + TIMEOUT))
until [ "$(curl -s -o /dev/null -w '%{http_code}' "${URL}/login")" = "200" ]; do
  if [ $SECONDS -ge $end ]; then
    echo "DefectDojo did not become ready within ${TIMEOUT}s" >&2
    docker compose ps >&2
    exit 1
  fi
  sleep 5
done
# The initializer creates the admin user and system settings; wait for it to exit 0.
until [ "$(docker compose ps -a --format '{{.Service}} {{.State}} {{.ExitCode}}' | awk '$1=="initializer"{print $2" "$3}')" = "exited 0" ]; do
  if [ $SECONDS -ge $end ]; then echo "initializer did not finish" >&2; exit 1; fi
  sleep 5
done
echo "ready"
