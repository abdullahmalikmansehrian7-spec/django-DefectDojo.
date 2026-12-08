# 7. Static analysis, white-box unit testing and mutation (owner: M1)

## 7.1 SonarQube

Command: `tests/team/static/sonar_local.sh` (SonarQube Community in Docker, `sonar-project.properties`,
sources `dojo/` without migrations/static/fixtures/locale/templates). Exported measures:
`tests/team/reports/sonar/`. **All values below come from that run.**

| Metric | Project value | What it shows / how we read it |
|---|---|---|
| Lines of code (ncloc) | ⟦RESULT⟧ | Size; normalises every other count. |
| Cyclomatic complexity | ⟦RESULT⟧ | Number of independent paths ⇒ lower bound on tests needed for branch coverage; high per-file values point to the decision-heavy rule code. |
| Cognitive complexity | ⟦RESULT⟧ | How hard the code is to understand (nesting weighs more); predicts review/maintenance cost. |
| Duplicated lines % / blocks | ⟦RESULT⟧ | Copy-paste; the BR2 invariants exist in **five** copies (two serializers, two UI forms, the service) — a change risk we test with parity MC/DC tests. |
| Code smells | ⟦RESULT⟧ | Maintainability issues; e.g. dead branch `if not len(status)` in `Finding.status`. |
| Bugs | ⟦RESULT⟧ | Reliability issues Sonar can prove statically. |
| Vulnerabilities / security hotspots | ⟦RESULT⟧ / ⟦RESULT⟧ | Security-sensitive code to review (hotspots need a human decision). |
| Coverage | ⟦RESULT⟧ | Only our unit tests feed `coverage.xml`, so project coverage is low by design; the business-logic functions are measured by our function-scoped gate (100 %). |
| Technical debt (sqale_index) / debt ratio | ⟦RESULT⟧ min / ⟦RESULT⟧ % | Estimated remediation effort for all smells. |
| Reliability / Security / Maintainability rating | ⟦RESULT⟧ / ⟦RESULT⟧ / ⟦RESULT⟧ | A–E grades derived from the worst issue severity / debt ratio. |

Business-logic files (`SONAR.md` table): ⟦RESULT: paste the per-file table for services.py,
finding/helper.py, risk_acceptance/helper.py, finding/models.py, finding/api/serializer.py⟧.
Interpretation to write after the run: which file carries the highest complexity per 100 LOC, whether
duplication is concentrated in the rule copies, and which risks (PR1, PR2) this supports.

## 7.2 Hand-calculated cyclomatic complexity — `services._validate_status_invariants`

CFG (conditions expanded for short-circuit evaluation):

![CFG](img/cfg_validate_status_invariants.png)

* Predicate nodes P = 10 (A, V, D | F, V | R, ¬W, ¬S | A, R) ⇒ **V(G) = P + 1 = 11**
* Graph formula: N = 16 nodes, E = 25 edges ⇒ **V(G) = E − N + 2 = 25 − 16 + 2 = 11**
* Regions of the planar CFG: 11
* Decision-level view (one node per `if`): 4 decisions ⇒ V(G) = 5 — this is what you get if
  compound conditions are not split, and it under-counts the paths MC/DC must cover.

SonarQube's Python complexity adds 1 per function, 1 per `if`, and 1 per `and`/`or` operator:
1 + 4 (`if`) + 6 (`or`, `and`, `and`, `and`, `and`, `and`) = **11 predicted**.
SonarQube reported: ⟦RESULT: value from rule python:FunctionComplexity with threshold 1, or the
function's complexity in the code viewer⟧. Comparison: ⟦RESULT: equal / explain difference⟧.

## 7.3 Unit tests — scope and coverage

Suite: `tests/team/unit/` (pytest + pytest-django, test doubles for DB/JIRA/Celery) and
`tests/team/recovery/` (real PostgreSQL). Command: `tests/team/run_in_container.sh tests/team/unit/run_unit.sh`.

| Test file | Rules | What it covers |
|---|---|---|
| `test_br2_br3_status_invariants_mcc.py` | BR2, BR3 | **complete MCC**: all 128 rows of the 7 conditions (`18_appendix_mcc_table.md`), exact message asserted |
| `test_br2_br3_mcdc_pairs.py` | BR2, BR3 | 10 MC/DC pairs × 2 implementations + create-serializer pairs; PUT defaults |
| `test_services_create_update.py` | BR1–BR5 | every branch of `create_finding`, `update_finding`, `_process_risk_acceptance`, `delete_finding`, `process_note_added`, `finding_deleted_mid_write` |
| `test_br5_severity_sla_status.py` | BR5, BR4 | severity maps, SLA deadline BVA (0, 1, 30 days; overflow clamp), days-remaining BVA (−1/0/+1), age, status labels |
| `test_br3_br4_risk_acceptance_helper.py` | BR3, BR4 | accept/unaccept transitions; 3-condition reactivation decision with MC/DC rows |
| `test_br4_close_finding_helper.py` | BR4 | close as mitigated / false positive / out of scope / duplicate; date normalisation |
| `test_mitigated_edit_rule.py` | WF2 | mitigated-edit gate (setting ∧ superuser); **DEF-03 regression test** |
| `test_v2_serializer_rules.py` | BR3, BR5 | remaining serializer branches |

Gate: `tests/team/tools/function_coverage.py` reads `coverage.json` and requires **100 % statement and
100 % branch coverage of the functions listed in `tests/team/tools/coverage_scope.yaml`** (the whole
of `services.py` + the rule functions of four other modules).

Result: ⟦RESULT: paste `unit-function-coverage.md` totals and the coverage-html screenshot⟧

**Justified uncovered code** (listed in `coverage_scope.yaml`, reported separately, never hidden):

| Location | Arc | Why it cannot be covered |
|---|---|---|
| `services._validate_mitigated_editable` `if errors:` | False | Infeasible: `attempting` is True only if `mitigated` or `mitigated_by` is non-null, and each adds an error, so `errors` is never empty at this point. |
| `FindingSerializer.validate` / `FindingCreateSerializer.validate` `if errors:` | False | Same reasoning (copied logic). |
| `Finding.status` `if not len(status):` | True | Infeasible: the preceding if/else always appends "Active" or "Inactive" — dead code; reported to Sonar as a smell. |

## 7.4 MCC and MC/DC on the critical module

Critical module: `dojo/finding/services.py`, function `_validate_status_invariants` (risk PR1, level 20).
Complete MCC = all 2⁷ = 128 combinations of the independent inputs (`18_appendix_mcc_table.md`).
MC/DC pairs derived from that table (each flips one condition, outcome flips, others fixed):

| Pair | Condition | True row → outcome | False row → outcome |
|---|---|---|---|
| MCDC-D1-A | is_active | MCC-080 → D1 | MCC-016 → OK |
| MCDC-D1-V | is_verified | MCC-048 → D1 | MCC-016 → OK |
| MCDC-D1-D | is_duplicate | MCC-080 → D1 | MCC-064 → OK |
| MCDC-D2-F | is_false_p | MCC-040 → D2 | MCC-032 → OK |
| MCDC-D2-V | is_verified | MCC-040 → D2 | MCC-008 → OK |
| MCDC-D3-R | is_risk_accepted | MCC-004 → D3 | MCC-000 → OK |
| MCDC-D3-W | was_risk_accepted | MCC-004 → D3 | MCC-006 → OK |
| MCDC-D3-S | enable_simple_ra | MCC-004 → D3 | MCC-005 → OK |
| MCDC-D4-A | is_active | MCC-070 → D4 | MCC-006 → OK |
| MCDC-D4-R | is_risk_accepted | MCC-070 → D4 | MCC-066 → OK |

Minimal MC/DC set: 13 distinct rows {000, 004, 005, 006, 008, 016, 032, 040, 048, 064, 066, 070, 080}
for 10 conditions in 4 decisions. The same pairs run against the live v2 serializers; the W pair does
not apply to creation (a new finding cannot already be accepted).
Further MC/DC sets: `risk_unaccept` reactivation (¬mitigated ∧ ¬false_p ∧ ¬out_of_scope — 4 rows),
`can_edit_mitigated_data` (setting ∧ superuser — 3 rows + null user).

## 7.5 Mutation testing

* **mutmut** (generic operators) on `dojo/finding/services.py` — config in `setup.cfg`.
* **Custom business-rule operators** (`tests/team/mutation/custom_operators.py`), 71 mutants on the
  baseline:

| Operator | Rule | Mutation | Mutants |
|---|---|---|---:|
| BRM1 ConditionDrop | BR2/BR3 (MC/DC) | remove one operand of an `and`/`or`, or a `not`, in an `if` | 43 |
| BRM2 RuleOrderSwap | BR2 | swap two consecutive `if …: raise` guards (rule priority) | 3 |
| BRM3 StatusFlagFlip | BR4 | flip `finding.<flag> = True/False` in transitions | 13 |
| BRM4 SeverityMapShift | BR5 | shift a severity mapping result to the neighbour class | 12 |

Runner validated on a toy module (`tests/team/mutation/selftest/`): 13 mutants, the 4 deliberately
untested behaviours survived, the rest were killed. While building it we found and fixed a
measurement error: two equal-length mutants written in the same second reused Python's cached
bytecode, so a mutant was reported "killed" by the previous mutant's code — the runner now deletes
the target's `.pyc` before each run.

Results: mutmut ⟦RESULT: killed/survived/timeout, score %⟧; custom ⟦RESULT: x/71, score %⟧
(`tests/team/reports/mutation/`).

**Surviving-mutant analysis (≥ 15)** — fill one row per survivor after the run:

| # | Mutant id | Mutation | Class (equivalent / missing test / weak assertion) | Reasoning | Action (test added → killed?) |
|---|---|---|---|---|---|
| 1 | ⟦⟧ | ⟦⟧ | ⟦⟧ | ⟦⟧ | ⟦⟧ |
| … | | | | | |

Candidates to check first (predicted from the code, confirm with the run): mutants inside the
`if errors:` false arc (equivalent — infeasible branch); string-literal mutants of log/notification
text in `create_finding` (weak assertion unless the event title is asserted); `push_to_jira` default
mutants (missing test); `_UNSET` sentinel identity mutants (equivalent).
