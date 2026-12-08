#!/usr/bin/env bash
# Four comparable runs: 1 VU x2 and 5 VUs x2, same build, same machine, same starting data
# (reset before every run). Raw k6 output + summaries go to tests/team/reports/perf/.
# Uses a local k6 binary if present, otherwise the grafana/k6 container.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
OUT=tests/team/reports/perf
mkdir -p "$OUT"
{
  echo "date: $(date -Iseconds)"; echo "host: $(uname -a)"
  echo "cpu: $(nproc) cores, $(grep -m1 'model name' /proc/cpuinfo 2>/dev/null | cut -d: -f2)"
  echo "mem: $(free -h 2>/dev/null | awk '/Mem/{print $2}')"
  echo "commit: $(git rev-parse HEAD)"
  docker compose images 2>/dev/null
} > "$OUT/environment.txt"

run_k6() {
  local vus=$1 label=$2
  tests/team/setup/reset.sh >/dev/null                       # same starting data for every run
  # 50 synthetic open findings so the list query returns a realistic page
  python3 tests/team/perf/seed_findings.py 50
  # k6 exits 99 when a threshold (target) is missed; that is a RESULT to report, so the exit
  # code is recorded next to the raw output instead of stopping the remaining runs.
  set +e
  if command -v k6 >/dev/null; then
    (cd tests/team/perf/k6 && k6 run -e VUS="$vus" -e LABEL="$label" open_findings_list.js) | tee "$OUT/$label-stdout.txt"
  else
    docker run --rm --user "$(id -u):$(id -g)" --network host -v "$PWD/tests/team:/team" -w /team/perf/k6 grafana/k6:0.57.0 \
      run -e VUS="$vus" -e LABEL="$label" open_findings_list.js | tee "$OUT/$label-stdout.txt"
  fi
  echo "k6 exit code: ${PIPESTATUS[0]} (0 = all targets met, 99 = a target was missed)" | tee -a "$OUT/$label-stdout.txt"
  set -e
}

run_k6 1 vu1-run1
run_k6 1 vu1-run2
run_k6 5 vu5-run1
run_k6 5 vu5-run2
python3 tests/team/perf/summarize.py "$OUT" | tee "$OUT/RESULTS.md"
for label in vu1-run1 vu1-run2 vu5-run1 vu5-run2; do
  test -s "$OUT/$label-summary.json" || { echo "Missing k6 summary: $label" >&2; exit 1; }
done

# Evaluate actual raw measurements, not merely the presence of output files.
python3 - "$OUT" <<'PY'
import json
import pathlib
import sys
p = pathlib.Path(sys.argv[1])
for label, limit in (("vu1-run1",500),("vu1-run2",500),("vu5-run1",1000),("vu5-run2",1000)):
    r = json.loads((p / (label + "-summary.json")).read_text())
    assert r["requests"] > 0 and r["p95_ms"] <= limit
    assert r["unexpected_failure_pct"] < 1 and r["thresholds_passed"]
PY
