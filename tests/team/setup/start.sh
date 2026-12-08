#!/usr/bin/env bash
# Build DefectDojo from THIS checkout (baseline commit) and start it on http://localhost:8080
# Usage: tests/team/setup/start.sh
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"

export DD_PORT="${DD_PORT:-8080}"
# Pin the images to the version of the baseline commit so every run uses the same build.
export DJANGO_VERSION="${DJANGO_VERSION:-sqe-baseline}"
export NGINX_VERSION="${NGINX_VERSION:-sqe-baseline}"

echo "[start] building images from commit $(git rev-parse HEAD)"
docker compose build
docker compose up -d

echo "[start] waiting for the initializer and the web UI ..."
tests/team/setup/wait_for_dd.sh "http://localhost:${DD_PORT}" 600
echo "[start] DefectDojo is up at http://localhost:${DD_PORT}"
tests/team/setup/reset.sh
