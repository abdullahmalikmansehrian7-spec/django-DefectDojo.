# 15. Test completion report

## 15.1 Tested / not tested
| Item | Tested | Not tested (reason) |
|---|---|---|
| WF1 UI + API | FR1–FR5, BR1, BR2, BR3, BR5 | CVSS vector parsing, endpoints/locations on findings (out of scope) |
| WF2 UI + API | FR6–FR11, BR2–BR4 | full risk acceptance with expiry, bulk edit, finding groups, JIRA (doubles only) |
| Access | FR12, AC-1…AC-6 | superuser-only configuration, Pro RBAC |
| Non-functional | usability, a11y (6 screens), passive security, performance of the list read, recovery of close/create | load > 5 VUs, soak, active security testing (excluded by the brief) |

## 15.2 Results summary
| Level | Executed | Passed | Failed | xfail (known defect) | Evidence |
|---|---:|---:|---:|---:|---|
| Unit + recovery | ⟦⟧ | ⟦⟧ | ⟦⟧ | ⟦⟧ | `reports/unit-junit.xml` |
| API + integration | ⟦⟧ | ⟦⟧ | ⟦⟧ | ⟦⟧ | `reports/api-junit.xml`, `api-coverage.md` |
| E2E (use cases, usability, a11y, access) | ⟦⟧ | ⟦⟧ | ⟦⟧ | ⟦⟧ | `reports/playwright-html/` |

## 15.3 Deviations from the plan
⟦what changed (scope, tools, schedule), why, effect on risk⟧

## 15.4 Open defects
⟦table from GitHub Issues: id, severity, priority, triage decision⟧

## 15.5 Residual risk per risk
| Risk | Level before | Tests & result | Open items | Residual level |
|---|---|---|---|---|
| PR1 | 20 | ⟦⟧ | ⟦DEF-04?⟧ | ⟦⟧ |
| PR2 | 15 | ⟦⟧ | ⟦⟧ | ⟦⟧ |
| PR5 | 15 | ⟦⟧ | ⟦⟧ | ⟦⟧ |
| PR4 | 12 | ⟦⟧ | ⟦DEF-01⟧ | ⟦⟧ |
| PR8 | 12 | ⟦⟧ | ⟦DEF-05/06, API-W1⟧ | ⟦⟧ |
| PR10 | 12 | ⟦⟧ | ⟦⟧ | ⟦⟧ |
| PR3 | 10 | ⟦⟧ | ⟦⟧ | ⟦⟧ |
| PR7 | 9 | ⟦⟧ | ⟦API-W3⟧ | ⟦⟧ |
| PR6 | 8 | ⟦⟧ | ⟦⟧ | ⟦⟧ |
| PR9 | 8 | ⟦⟧ | ⟦DEF-02, a11y⟧ | ⟦⟧ |

## 15.6 Release criteria — actual versus target
| Criterion | Target | Actual | Met? |
|---|---|---|---|
| X1 BR2/BR4 decision-table + state-transition tests; open Critical/Major on WF2 status rules | 100 % pass, 0 | ⟦⟧ | ⟦⟧ |
| X2 Access decisions; High ZAP alerts on workflow routes | 6/6, 0 | ⟦⟧ | ⟦⟧ |
| X3 p95 at 1 VU / 5 VUs; unexpected failures | ≤ 500 / ≤ 1000 ms; < 1 % | ⟦⟧ | ⟦⟧ |

## 15.7 Recommendation
Decision rule agreed in the plan: **RELEASE** only if X1–X3 are all met and no open Critical/P1 defect
remains; otherwise **HOLD** with the list of blocking items.
⟦RELEASE / HOLD — one paragraph citing the evidence⟧
(Note from source review: if DEF-04 is confirmed and still open, X1 is not met → HOLD.)
