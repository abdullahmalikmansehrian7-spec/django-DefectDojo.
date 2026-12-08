#!/usr/bin/env bash
# Run from the unpacked overlay on a Linux/WSL machine with Docker Desktop integration.
# All evidence is real execution output. No account changes or commits are made by this runner.
set -Eeuo pipefail
umask 077
OVERLAY=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
BASE=e124099062ddb7fc91d2121071cac15875eace69
UPSTREAM=https://github.com/DefectDojo/django-DefectDojo.git
DEST=$(realpath -m "${1:-$HOME/sqe-defectdojo-work}")
if [ "$DEST" = "$OVERLAY" ]; then echo 'Choose a separate checkout directory.' >&2; exit 2; fi
for x in git docker python3 node npm curl timeout; do command -v "$x" >/dev/null || { echo "Missing requirement: $x" >&2; exit 2; }; done
docker info >/dev/null || { echo 'Start Docker Desktop and enable WSL integration.' >&2; exit 2; }
docker compose version >/dev/null
if [ ! -e "$DEST" ]; then
  git clone "$UPSTREAM" "$DEST"
  git -C "$DEST" cat-file -e "$BASE^{commit}"
  git -C "$DEST" switch -c sqe-main "$BASE"
  git -C "$DEST" tag sqe-baseline "$BASE"
else
  [ -d "$DEST/.git" ] || { echo 'Destination already exists but is not a Git checkout.' >&2; exit 2; }
  git -C "$DEST" merge-base --is-ancestor "$BASE" HEAD || { echo 'Destination does not descend from the specified baseline.' >&2; exit 2; }
  [ -z "$(git -C "$DEST" status --porcelain)" ] || { echo 'Destination contains uncommitted changes; use a fresh checkout.' >&2; exit 2; }
fi
cd "$DEST"
# Overlay files are copied only if they do not conflict with existing tracked files.
python3 - "$OVERLAY" <<'PY'
import sys, pathlib, shutil, subprocess
src=pathlib.Path(sys.argv[1]); dest=pathlib.Path.cwd()
paths=[]
for part in ('tests/team','docs/sqe','.github/ISSUE_TEMPLATE','.github/workflows'):
    paths.extend(p for p in (src/part).rglob('*') if p.is_file())
paths.extend(src/p for p in ('setup.cfg','sonar-project.properties','SQE_SUBMISSION_GUIDE.md'))
for p in paths:
    q=dest/p.relative_to(src)
    if q.exists() and q.read_bytes()!=p.read_bytes():
        raise SystemExit(f'Overlay conflict: {q.relative_to(dest)}. Review/merge this file instead of overwriting upstream.')
for p in paths:
    q=dest/p.relative_to(src); q.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(p,q)
PY
# Limit browser/API/security and performance runs to the team's synthetic local instance.
export DD_PORT=8080 DD_BASE_URL=http://localhost:8080
unset ZAP_PROXY
RUN=$(date -u +%Y%m%dT%H%M%SZ)
EVIDENCE="$HOME/sqe-private-evidence-$RUN"
mkdir -p "$EVIDENCE/logs" "$EVIDENCE/browser"
STATUS="$EVIDENCE/stages.tsv"
printf 'stage\tstatus\texit_code\tstarted_utc\tended_utc\n' > "$STATUS"
record() { printf '%s\t%s\t%s\t%s\t%s\n' "$1" "$2" "$3" "$4" "$(date -u +%FT%TZ)" >> "$STATUS"; }
stage() {
  local name=$1 limit=$2 start rc; shift 2; start=$(date -u +%FT%TZ)
  echo "=== $name ==="
  if timeout --kill-after=30s "$limit" "$@" > "$EVIDENCE/logs/$name.log" 2>&1; then
    record "$name" COMPLETED 0 "$start"; return 0
  else
    rc=$?; record "$name" NONZERO "$rc" "$start"; echo "Stage $name returned $rc; see private log."; return 1
  fi
}
skip() { record "$1" SKIPPED_DEPENDENCY NA "$(date -u +%FT%TZ)"; }
finish() {
  # Copy generated evidence locally; it can include session data and MUST NOT be made public unreviewed.
  if [ -d tests/team/reports ]; then cp -a tests/team/reports "$EVIDENCE/reports"; fi
  git rev-parse HEAD > "$EVIDENCE/checkout-head.txt"
  git status --short > "$EVIDENCE/git-status.txt"
  git diff --stat > "$EVIDENCE/git-diff-stat.txt"
  printf 'Private evidence folder: %s\n' "$EVIDENCE"
  cat "$STATUS"
  printf '\nCOMPLETED means process exit 0, not a confirmed release criterion. Inspect raw reports.\n'
}
trap finish EXIT
stage python_dependencies 15m bash -c 'python3 -m venv "$1" && "$1/bin/python" -m pip install -r tests/team/requirements-team.txt' _ "$EVIDENCE/venv" || exit 1
export PATH="$EVIDENCE/venv/bin:$PATH"
stage offline 10m python tests/team/tools/verify_offline.py || exit 1
stage datagen 10m bash tests/team/datagen/regen_demo.sh || exit 1
stage start 90m bash tests/team/setup/start.sh || exit 1
stage unit_recovery 90m bash tests/team/run_in_container.sh tests/team/unit/run_unit.sh || :
stage mutation 180m bash tests/team/run_in_container.sh tests/team/mutation/run_mutation.sh || :
if [ -s tests/team/reports/coverage.xml ]; then
  stage sonar 45m bash tests/team/static/sonar_local.sh || :
else skip sonar; fi
if stage reset_api 10m bash tests/team/setup/reset.sh; then
  stage api 45m python -m pytest -c tests/team/api/pytest.ini --rootdir . tests/team/api || :
else skip api; fi
if stage browser_install 30m bash -c 'cd tests/team/e2e && npm install && npx playwright install --with-deps chromium'; then
  if stage reset_browser 10m bash tests/team/setup/reset.sh; then
    stage browser 60m bash -c 'cd tests/team/e2e && SQE_CAPTURE_SCREENSHOTS=1 npx playwright test specs usability security' || :
    for p in playwright-html playwright-junit.xml playwright-results.json; do
      [ ! -e "tests/team/reports/$p" ] || cp -a "tests/team/reports/$p" "$EVIDENCE/browser/"
    done
    [ ! -d tests/team/e2e/test-results ] || cp -a tests/team/e2e/test-results "$EVIDENCE/browser/"
  else skip browser; fi
  if stage reset_a11y 10m bash tests/team/setup/reset.sh; then
    stage axe_before 30m bash -c 'cd tests/team/e2e && A11Y_LABEL=before SQE_CAPTURE_SCREENSHOTS=1 npx playwright test a11y' || :
    stage lighthouse_before 30m bash -c 'cd tests/team/e2e && node ../a11y/prepare-targets.cjs && LH_LABEL=before npx lhci collect --config=../a11y/lighthouserc.cjs && LH_LABEL=before npx lhci upload --config=../a11y/lighthouserc.cjs' || :
    if compgen -G 'tests/team/reports/a11y/before/axe-*.json' >/dev/null && compgen -G 'tests/team/reports/lighthouse/before/*.json' >/dev/null; then
      stage accessibility_merge 5m python tests/team/a11y/merge_findings.py before || :
    else skip accessibility_merge; fi
  else skip axe_before; skip lighthouse_before; skip accessibility_merge; fi
  if stage reset_zap 10m bash tests/team/setup/reset.sh; then
    stage zap_passive 90m bash tests/team/security/zap/run_zap_passive.sh || :
  else skip zap_passive; fi
else
  for s in browser axe_before lighthouse_before accessibility_merge zap_passive; do skip "$s"; done
fi
stage dependency_audit 40m bash tests/team/security/dependency-audit.sh || :
stage k6_four_runs 30m bash tests/team/perf/run_k6.sh || :
stage tool_versions 5m bash -c 'bash tests/team/setup/versions.sh > tests/team/reports/tool-versions.txt' || :
skip accessibility_after_review_and_fix
skip github_prs_and_branch_protection
# These require actual findings review and authenticated team ownership; do not automate a fake pass.
if grep -Eq $'\t(NONZERO|SKIPPED_DEPENDENCY)\t' "$STATUS"; then exit 1; fi
