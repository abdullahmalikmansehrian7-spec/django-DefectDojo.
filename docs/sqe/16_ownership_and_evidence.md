# 16. Area ownership and evidence index

| Area (brief §6) | Owner | Files they commit | Viva rerun |
|---|---|---|---|
| (1) static analysis, white-box, mutation, CI | M1 ⟦⟧ | `tests/team/unit/`, `tests/team/tools/function_coverage.py`, `coverage_scope.yaml`, `tests/team/mutation/`, `tests/team/static/`, `setup.cfg`, `sonar-project.properties`, `.github/workflows/` | `run_unit.sh`, explain MCC-080 vs MCC-016 |
| (2) API testing and data generation | M2 ⟦⟧ | `tests/team/datagen/`, `tests/team/api/` | `test_create_ep_bva[...title-015]`, `regen_demo.sh` |
| (3) use cases, usability, accessibility, security, performance | M3 ⟦⟧ | `tests/team/e2e/`, `tests/team/a11y/`, `tests/team/security/`, `tests/team/perf/`, `tests/team/recovery/` | UC5-EXC1, AC-2, k6 1 VU |
| Test management (shared) | all | `docs/sqe/*` | risk register, RTM |

Each member commits their own files from their own GitHub account (commit history is checked).

## Evidence links (fill with GitHub URLs)
| Evidence | Link |
|---|---|
| Fork, `sqe-main`, tag `sqe-baseline` | ⟦⟧ |
| CI run — fix PR before (red) / after (green) | ⟦⟧ / ⟦⟧ |
| Blocked PR | ⟦⟧ |
| Defect issues | ⟦⟧ |
| Coverage HTML, unit-function-coverage.md | ⟦⟧ |
| Mutation reports | ⟦⟧ |
| SonarQube SONAR.md + screenshots | ⟦⟧ |
| API coverage, junit | ⟦⟧ |
| Playwright HTML report | ⟦⟧ |
| Lighthouse + axe before/after | ⟦⟧ |
| ZAP passive report, dependency audit | ⟦⟧ |
| k6 raw output + RESULTS.md | ⟦⟧ |
