# 14. Weekly progress reports and GQM metrics

## 14.1 GQM model
**Goal:** assess whether WF1/WF2 are ready for release, from the test team's viewpoint, in this project.

| Question | Metric | Formula | Target |
|---|---|---|---|
| Q1 How defective is the business logic under test? | M1 defect density | confirmed defects ÷ KLOC of the business-logic scope (ncloc of the functions in `coverage_scope.yaml`, from `function_coverage.py` statement totals) | trend ↓ after fixes |
| Q2 How completely are the requirements tested? | M2 requirements coverage | requirements with ≥ 1 executed test ÷ 17; passed-requirements ÷ 17 | 100 % / ≥ 90 % |
| Q3 How effective are our fixes? | M3 reopen rate | reopened defects ÷ defects marked fixed | < 10 % |
| (supporting) | test pass rate, mutation score, open defects by severity | from reports | gates in §13 |

## 14.2 Weekly report template (one per week, committed as `docs/sqe/weekly/week-N.md`)

| Section | Content |
|---|---|
| Period / author | ⟦⟧ |
| Planned vs done | tasks from plan §2.6 with status (done / late / not started) |
| Effort | hours per area this week and cumulative vs PERT estimate (§3) |
| Metrics | M1, M2, M3 + pass rate, coverage, mutation score — value and trend |
| Risks | changes in L/I, new risks, risks closed |
| Deviations | what differs from the plan and why |
| **Control actions** | decision taken to bring the work back to plan (who, by when) |
| Next week | planned tasks |

## 14.3 Weekly log
| Week | Planned | Actual | M1 density | M2 coverage | M3 reopen | Control action |
|---|---|---|---|---|---|---|
| 1 | ⟦⟧ | ⟦⟧ | ⟦⟧ | ⟦⟧ | ⟦⟧ | ⟦⟧ |
| 2 | ⟦⟧ | ⟦⟧ | ⟦⟧ | ⟦⟧ | ⟦⟧ | ⟦⟧ |
| 3 | ⟦⟧ | ⟦⟧ | ⟦⟧ | ⟦⟧ | ⟦⟧ | ⟦⟧ |
| 4 | ⟦⟧ | ⟦⟧ | ⟦⟧ | ⟦⟧ | ⟦⟧ | ⟦⟧ |
| 5 | ⟦⟧ | ⟦⟧ | ⟦⟧ | ⟦⟧ | ⟦⟧ | ⟦⟧ |

Reading the metrics in context: a rising defect density in week 3 is expected (API and E2E suites
start executing) and is not a quality drop; coverage below 100 % before week 4 reflects suites not
yet written; a reopen rate is meaningless with fewer than ~5 fixed defects — report the counts too.
