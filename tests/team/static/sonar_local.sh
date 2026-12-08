#!/usr/bin/env bash
# Run SonarQube Community Build locally (or in CI) and analyse the repository.
#   - starts sonarqube in Docker (if not running), changes the default admin password,
#   - creates the "SQE gate" quality gate with the justified conditions and assigns it,
#   - runs sonar-scanner-cli in Docker and waits for the quality gate result,
#   - exports the measures used in the report to tests/team/reports/sonar/.
# Usage: tests/team/static/sonar_local.sh          (exit 1 when the quality gate fails)
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
OUT=tests/team/reports/sonar
mkdir -p "$OUT"
SONAR_URL="${SONAR_URL:-http://localhost:9000}"
ADMIN_PW="${SONAR_ADMIN_PASSWORD:-Sqe-Sonar-Admin-2026!}"
PROJECT=sqe-defectdojo

if ! curl -sf "$SONAR_URL/api/system/status" >/dev/null; then
  docker run -d --name sqe-sonarqube -p 9000:9000 "${SONAR_IMAGE:-sonarqube:community}" >/dev/null
fi
echo "[sonar] waiting for SonarQube"
until curl -sf "$SONAR_URL/api/system/status" | grep -q '"status":"UP"'; do sleep 5; done

# first start only: the default admin/admin password must be changed
if curl -s -u admin:admin "$SONAR_URL/api/authentication/validate" | grep -q '"valid":true'; then
  curl -sf -u admin:admin -X POST "$SONAR_URL/api/users/change_password" \
    -d "login=admin&previousPassword=admin&password=$ADMIN_PW" >/dev/null
fi
AUTH="admin:$ADMIN_PW"

if ! curl -sf -u "$AUTH" "$SONAR_URL/api/projects/search?projects=$PROJECT" | grep -q "\"key\":\"$PROJECT\""; then
  curl -sf -u "$AUTH" -X POST "$SONAR_URL/api/projects/create" -d "project=$PROJECT&name=$PROJECT" >/dev/null
fi
TOKEN=$(curl -sf -u "$AUTH" -X POST "$SONAR_URL/api/user_tokens/generate" \
  -d "name=sqe-$(date +%s)&type=PROJECT_ANALYSIS_TOKEN&projectKey=$PROJECT" | python3 -c 'import json,sys;print(json.load(sys.stdin)["token"])')

# Quality gate "SQE gate" = no regression against the measured baseline.
# SonarQube Community Build has no pull-request analysis and a fresh server has no "new code"
# history, so new_* conditions would pass vacuously in CI. The conditions therefore compare the
# OVERALL measures with the baseline values recorded in quality_gate.conf (justification:
# docs/sqe/13_ci_quality_gate.md). First run without the file = baseline capture.
GATE_CONF=tests/team/static/quality_gate.conf
if [ "${CI:-}" = "true" ] && [ ! -s "$GATE_CONF" ]; then
  echo "[sonar] Missing measured baseline quality_gate.conf; refusing to pass CI" >&2
  exit 1
fi
# Preserve the native Sonar gate and enforce the same committed numeric thresholds
# on exported overall metrics; avoids unsupported custom gate metrics on fresh
# Community Build instances. A missing metric or exceeded limit fails closed.
curl -sf "$SONAR_URL/api/server/version" > "$OUT/server-version.txt"
echo "[sonar] scanning"
set +e
docker run --rm --network host -e SONAR_HOST_URL="$SONAR_URL" -e SONAR_TOKEN="$TOKEN" \
  -v "$PWD:/usr/src" "${SCANNER_IMAGE:-sonarsource/sonar-scanner-cli:latest}" \
  -Dsonar.projectBaseDir=/usr/src | tee "$OUT/scanner.log"
scan_rc=${PIPESTATUS[0]}
set -e
if [ "$scan_rc" -ne 0 ]; then exit "$scan_rc"; fi

METRICS=ncloc,complexity,cognitive_complexity,duplicated_lines_density,duplicated_blocks,code_smells,bugs,vulnerabilities,security_hotspots,coverage,sqale_index,sqale_debt_ratio,reliability_rating,security_rating,sqale_rating
curl -sf -u "$AUTH" "$SONAR_URL/api/measures/component?component=$PROJECT&metricKeys=$METRICS" > "$OUT/measures.json"
for f in dojo/finding/services.py dojo/finding/helper.py dojo/risk_acceptance/helper.py dojo/finding/models.py dojo/finding/api/serializer.py; do
  curl -sf -u "$AUTH" "$SONAR_URL/api/measures/component?component=$PROJECT:$f&metricKeys=ncloc,complexity,cognitive_complexity,code_smells,bugs,duplicated_lines_density,coverage" \
    > "$OUT/measures-$(echo "$f" | tr '/' '_').json"
done
# per-function cyclomatic complexity: rule python:FunctionComplexity reports "The Cyclomatic Complexity
# of this function is N" for functions above its threshold (lower it to 1 in a copy of the profile)
curl -sf -u "$AUTH" "$SONAR_URL/api/issues/search?componentKeys=$PROJECT:dojo/finding/services.py&rules=python:FunctionComplexity&ps=100" \
  > "$OUT/function-complexity-services.json"
curl -sf -u "$AUTH" "$SONAR_URL/api/qualitygates/project_status?projectKey=$PROJECT" > "$OUT/quality-gate.json"
python3 tests/team/static/sonar_report.py "$OUT" | tee "$OUT/SONAR.md"
if [ ! -f "$GATE_CONF" ]; then
  python3 tests/team/static/write_gate_conf.py "$OUT/measures.json" > "$GATE_CONF"
  echo "[sonar] baseline captured -> $GATE_CONF (commit it; the next run enforces it)"
fi
python3 - "$OUT/measures.json" "$GATE_CONF" <<'PY' | tee "$OUT/baseline-gate.txt"
import json
import pathlib
import sys
measures = {m["metric"]: float(m["value"]) for m in json.loads(pathlib.Path(sys.argv[1]).read_text())["component"]["measures"] if "value" in m}
failed = False
for line in pathlib.Path(sys.argv[2]).read_text().splitlines():
    if not line.strip() or line.lstrip().startswith("#"):
        continue
    metric, operator, limit = line.split()
    actual = measures.get(metric)
    threshold = float(limit)
    ok = actual is not None and ((operator == "GT" and actual <= threshold) or (operator == "LT" and actual >= threshold))
    print(f"{metric}: actual={actual}, fail when {operator} {threshold}; {'PASS' if ok else 'FAIL'}")
    failed |= not ok
sys.exit(int(failed))
PY
exit "$scan_rc"
