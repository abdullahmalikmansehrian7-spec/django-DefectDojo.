# 2. Test plan (IEEE 829 / ISO 29119-3 structure) — version 1.0, kept up to date in Git

## 2.1 Scope
**In scope:** WF1 *Record a finding* and WF2 *Triage a finding* of the Findings module, through the
UI and API v2; their server-side business logic (`dojo/finding/services.py`, the rule functions in
`dojo/finding/models.py`, `dojo/finding/helper.py`, `dojo/risk_acceptance/helper.py`, the
validate methods of `dojo/finding/api/serializer.py`); access control for the two roles; usability and
accessibility of the task screens; passive security; performance of the open-findings list; recovery
of the close operation.
**Out of scope:** importers/parsers, JIRA/GitHub integrations (replaced by test doubles),
deduplication algorithms, full risk acceptance with expiry, API v3 routes, Pro features, upstream tests.

## 2.2 Approach by risk level (from the risk register, section 4)

| Risk level (L×I) | Depth | Techniques applied |
|---|---|---|
| High (15–25) | exhaustive | full MCC (128 rows) + MC/DC pairs, 100 % statement+branch, decision table (64 rules at API), state transition (all allowed + ≥1 disallowed per state), mutation with custom operators, E2E with postconditions |
| Medium (8–14) | thorough | EP + 3-point BVA on every input (generated), use-case flows (main + 2 alt + 2 exc), access matrix, cross-workflow read-back |
| Low (1–7) | sampling | smoke E2E, passive scan, Lighthouse/axe on key screens only |

## 2.3 Roles and area ownership

| Member | Area owned (examined in viva) | Also does |
|---|---|---|
| M1 ⟦Name, Roll⟧ | (1) static analysis, white-box unit tests, mutation, CI gate | UC1, UC2 |
| M2 ⟦Name, Roll⟧ | (2) API testing, OpenAPI spec, test data generator | UC3, UC4 |
| M3 ⟦Name, Roll⟧ | (3) use cases, usability, accessibility, security, performance & recovery | UC5, UC6 |
| all | test management (plan, estimates, risk register, traceability, defects, reports) | weekly review |

(Pair: area 3 is split — M1 takes security + performance, M2 takes use cases + usability/accessibility.)

## 2.4 Environment
Docker Compose stack built from the baseline commit on one machine:
⟦CPU / RAM / OS of the test machine⟧; Chromium (Playwright ⟦version⟧); SonarQube Community
(Docker); OWASP ZAP stable (Docker); k6 ⟦version⟧; CI on GitHub-hosted `ubuntu-latest`.
Tool versions: `tests/team/reports/tool-versions.txt`.

## 2.5 Test data
Synthetic only, created by `tests/team/setup/seed.py` and per-test through the API; API EP/BVA
values come exclusively from the generator (`tests/team/datagen/generated/test_data.json`). No real
vulnerability data, no personal data. Reset between runs with `reset.sh`.

## 2.6 Schedule (planned)

| Week | Dates | Work |
|---|---|---|
| 1 | ⟦…⟧ | registration, baseline, scope/test basis, SonarQube baseline, risk register v1, plan v1 |
| 2 | ⟦…⟧ | unit tests + MCC/MC-DC, OpenAPI spec + generator, use-case specs |
| 3 | ⟦…⟧ | API tests, Playwright use cases, CI gate, mutation |
| 4 | ⟦…⟧ | usability/accessibility, security, performance, recovery, defect RCA |
| 5 | ⟦…⟧ | fix PR, blocked PR, completion report, report assembly, viva rehearsal |

## 2.7 Criteria

**Entry:** stack builds and starts from the baseline commit; `reset.sh` succeeds; the generated test
data matches the committed spec; each member has run the suite once locally.

**Exit (measurable; X1–X3 are the three release criteria, X1/X2 tied to the highest risks):**

| ID | Criterion | Target | Linked risks |
|---|---|---|---|
| X1 | Functional (BR2/BR4): all decision-table and state-transition tests pass; no open defect of severity Critical/Major on WF2 status rules | 100 % pass, 0 open Critical/Major | PR1, PR2 |
| X2 | Security (access): all access decisions AC-1…AC-6 behave as specified; 0 High ZAP passive alerts on the workflow routes | 6/6, 0 High | PR5 |
| X3 | Performance: open-findings list p95 ≤ 500 ms at 1 VU and ≤ 1000 ms at 5 VUs, unexpected failures < 1 % | both runs of each load | PR7 |
| X4 | Coverage/mutation gates green in CI (100 % stmt+branch of business logic, mutmut ≥ 80 %, custom ≥ 90 %) | green | PR1–PR3 |
| X5 | Requirements coverage | 12/12 FR and 5/5 BR traced to ≥ 1 passing test | all |

**Suspension:** the stack cannot be built/started; > 20 % of a suite fails for an environmental
reason; a blocker defect prevents executing a workflow; CI unavailable > 1 day.
**Resumption:** cause removed, `reset.sh` rerun, the suspended suite rerun from the beginning.

## 2.8 Project risks and mitigations
See register entries PJ1–PJ3 (section 4). Mitigations: CI cache and nightly local runs (build time),
per-member ownership with weekly cross-review (knowledge concentration before the viva), version pins
and the `regen_demo.sh` rehearsal (live task readiness).

## 2.9 Deliverables
Test basis, this plan, estimates, risk register, traceability matrix, use-case specs, test code and
generated data, CI workflow, reports under `tests/team/reports/`, defect issues with RCA, weekly
reports, completion report, AI-use record.
