# SQE final project - team test suite for DefectDojo

Upstream: https://github.com/DefectDojo/django-DefectDojo (BSD 3-Clause)
Baseline commit: `e124099062ddb7fc91d2121071cac15875eace69` (release 3.5.400, 30 Nov 2026)
Module: **Findings**. WF1 = *Record a finding*, WF2 = *Triage a finding* (verify / close / false
positive / risk-accept / reopen). Shared record: the `Finding` row and the test's open-finding count.

Everything we wrote lives in `tests/team/`, `docs/sqe/`, `.github/workflows/sqe-quality-gate.yml`,
`sonar-project.properties` and `setup.cfg`. Upstream tests (`unittests/`, `tests/`) are not ours
and earn no marks.

## 1. Install, start, seed, reset

Requirements: Docker 24+ with Compose v2, Python 3.12+, Node 22, ~8 GB RAM, ports 8080/9000/8090 free.

```bash
git clone <our fork> && cd django-DefectDojo
git checkout sqe-main
tests/team/setup/start.sh     # builds images FROM THIS COMMIT, starts the stack, seeds data
tests/team/setup/reset.sh     # reset between runs: deletes every SQE-* object, re-seeds, new tokens
tests/team/setup/versions.sh > tests/team/reports/tool-versions.txt
```
`reset.sh` writes `tests/team/setup/.seed.json` (ids + API tokens of the three synthetic users:
`sqe_staff`, `sqe_member`, `sqe_outsider`). Do not commit it.

## 2. Run each activity

| Activity (owner) | Command | Evidence written to `tests/team/reports/` |
|---|---|---|
| Unit + coverage gate (M1) | `tests/team/run_in_container.sh tests/team/unit/run_unit.sh` | `coverage-html/`, `coverage.xml`, `unit-function-coverage.md`, `unit-junit.xml` |
| Mutation (M1) | `tests/team/run_in_container.sh tests/team/mutation/run_mutation.sh` | `mutation/` |
| SonarQube (M1) | `tests/team/static/sonar_local.sh` | `sonar/SONAR.md`, `sonar/*.json` |
| Test data generation (M2) | `tests/team/datagen/regen_demo.sh` | `datagen/generated/…`, `generated/changed/DIFF.md` |
| API + integration (M2) | `python -m pytest -c tests/team/api/pytest.ini --rootdir . tests/team/api` | `api-junit.xml`, `api-coverage.md` |
| Use cases E2E (all) | `cd tests/team/e2e && npm ci && npx playwright install chromium && npx playwright test specs` | `playwright-html/` |
| Usability + keyboard (M3) | `npx playwright test usability` | `playwright-html/` |
| axe-core (M3) | `A11Y_LABEL=before npx playwright test a11y` | `a11y/before/` |
| Lighthouse (M3) | `node ../a11y/prepare-targets.cjs && LH_LABEL=before npx lhci collect --config=../a11y/lighthouserc.cjs && LH_LABEL=before npx lhci upload --config=../a11y/lighthouserc.cjs` | `lighthouse/before/` |
| Merge a11y issues (M3) | `python tests/team/a11y/merge_findings.py before` | `a11y/before/issues.csv` |
| Access checks (M3) | `npx playwright test security` | `security/access-checks.json`, screenshots |
| ZAP passive (M3) | `tests/team/security/zap/run_zap_passive.sh` | `security/zap-passive.*` |
| Dependency audit (M3) | `tests/team/security/dependency-audit.sh` | `security/pip-audit.*`, `packages-checked.txt` |
| Performance (M3) | `tests/team/perf/run_k6.sh` | `perf/RESULTS.md`, raw summaries, `environment.txt` |
| Recovery (M3) | part of `run_unit.sh` (`tests/team/recovery`) | `unit-junit.xml` |

After the accessibility fix: copy `tests/team/a11y/fixed-screen/close_finding.after.html` over
`dojo/templates/dojo/close_finding.html` (in its own PR), restart, rerun axe and Lighthouse with
`after` labels, then `python tests/team/a11y/merge_findings.py --compare before after`.

## 3. Known-defect tests
A test that fails on the baseline because of a confirmed defect is triaged in GitHub Issues and then
marked `@pytest.mark.xfail(strict=True, reason="DEF-xx ...")` (or `test.fail()` in Playwright) so the
gate stays meaningful; `strict` makes the marker fail the build as soon as the defect is fixed, which
forces the marker's removal in the fix PR.
