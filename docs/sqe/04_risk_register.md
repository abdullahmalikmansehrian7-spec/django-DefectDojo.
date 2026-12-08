# 4. Risk register and risk-based test design

Scale 1–5 for likelihood (L) and impact (I); level = L × I on a 5 × 5 matrix:
**High 15–25**, **Medium 8–14**, **Low 1–7**. The level decides technique and depth (plan §2.2).
Status and residual risk are updated in the weekly reports and closed in the completion report.

## 4.1 Product risks

| ID | Risk (what could go wrong → consequence) | L | I | Level | Technique & depth (tests) | Exit criterion |
|---|---|---:|---:|---|---|---|
| PR1 | A path bypasses the BR2 status invariants (e.g. UI reopen, PATCH defaults) → an active duplicate / verified false positive is stored → wrong open-finding metrics and SLAs | 4 | 5 | **20 High** | full MCC (128) + MC/DC on 3 implementations; API decision table (64 + 9 rules); state transitions; UC5-EXC1; custom mutants BRM1/BRM2 | X1, X4 |
| PR2 | A lifecycle transition (close / accept / unaccept / reopen) leaves wrong flags → finding disappears from or wrongly stays in the open list | 3 | 5 | **15 High** | state-transition (13 allowed, 8 disallowed); unit tests of helpers; BRM3 status-flag mutants; UC3–UC6 postconditions | X1 |
| PR5 | Broken access control after the 3.x authorization rewrite (RBAC → staff/membership) → member deletes findings or reads another product's findings | 3 | 5 | **15 High** | access matrix AC-1…AC-6 (UI) + API access tests; source review of `authorization.py`; ZAP passive | X2 |
| PR4 | Boundary validation gaps (CVSS, EPSS, title length, closing note) → invalid or silently truncated data | 4 | 3 | 12 Medium | generated EP + 3-point BVA on every input; UC2-EXC1/2; UC3-EXC2 | X5 |
| PR8 | Non-atomic writes / non-idempotent retries → orphan or duplicate notes/findings | 3 | 4 | 12 Medium | recovery tests (close, create); repeated-request API tests | X5 |
| PR10 | Vulnerable dependency or weak session/cookie configuration | 3 | 4 | 12 Medium | pip-audit + npm audit; ZAP passive; controls SC-1…SC-3 | X2 |
| PR3 | Simple risk acceptance possible where the product disables it (BR3) | 2 | 5 | 10 Medium | decision rules D3 (unit MC/DC, API), UC6-EXC1 | X1 |
| PR7 | Open-findings list slows down under concurrent triage | 3 | 3 | 9 Medium | k6 1 VU and 5 VUs, 2 runs each, p95 + failure targets | X3 |
| PR6 | Severity → numerical severity / SLA deadline mis-derived | 2 | 4 | 8 Medium | unit BVA on SLA days and deadlines; BRM4 mutants; UC2 | X4 |
| PR9 | Error messages unclear or forms inaccessible (keyboard, screen reader) → wrong triage, excluded users | 4 | 2 | 8 Medium | usability task tests, keyboard test, Lighthouse + axe before/after | — |

## 4.2 Project risks

| ID | Risk | L | I | Level | Mitigation / contingency |
|---|---|---:|---:|---|---|
| PJ2 | Knowledge concentrated in each area owner → a member cannot explain a shared component in the viva | 3 | 5 | **15 High** | weekly cross-review, each member reruns another area's suite, viva rehearsal in week 5 |
| PJ1 | Long build/run time of the DefectDojo stack and CI → schedule slip | 4 | 3 | 12 Medium | layer cache, nightly local runs, start CI work in week 2 |
| PJ3 | Tool/runtime drift (Python 3.14 support of mutmut, Sonar, Lighthouse) → a tool cannot run | 3 | 3 | 9 Medium | pinned versions, custom mutation runner as fallback, versions recorded per run |

## 4.3 5 × 5 matrix

![Risk matrix](img/risk_matrix.png)

## 4.4 Linking findings to risks
Every defect, endpoint weakness, accessibility issue, security observation and performance
result in sections 8–12 names the risk it materialises (column "Risk"), and the completion
report states the residual risk per entry.
