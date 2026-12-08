# 5. Requirements traceability matrix

Status column is filled from the junit/Playwright reports of the final run (`tests/team/reports/`).
Requirements coverage = requirements with ≥ 1 executed test ÷ all requirements (target X5: 100 %);
"passed coverage" counts only requirements whose tests all pass.

| Req | Unit (tests/team/unit, recovery) | API (tests/team/api) | E2E (tests/team/e2e) | Risk | Status |
|---|---|---|---|---|---|
| FR1 | test_create_minimal_finding…, test_create_with_all_optional_relations | test_create_ep_bva[valid…], test_access_api::test_member_may_create… | UC1-MAIN, UC1-ALT1, USE-WF1 | PR4 | ⟦⟧ |
| FR2 | test_severity_mappings, test_sla_expiration_date_bva, test_sla_days_remaining_bva | test_create_ep_bva (numerical_severity read-back), test_wf1_then_wf2… | UC1-MAIN, UC2-MAIN, UC2-ALT1 | PR6 | ⟦⟧ |
| FR3 | test_validate_severity_\* | test_create_ep_bva, test_patch_ep_bva, test_close_ep_bva, test_list_query_ep_bva | UC2-EXC1, UC2-EXC2, UC3-EXC2 | PR4 | ⟦⟧ |
| FR4 | MCC 128 rows, MCDC pairs (create serializer), test_create_enforces_status_invariants…, test_create_risk_accepted_requires… | test_create_decision_table (64) | UC1-EXC1 | PR1, PR3 | ⟦⟧ |
| FR5 | – | test_wf1_then_wf2_updates_shared_open_count, test_list_query_ep_bva | UC1-MAIN | PR2 | ⟦⟧ |
| FR6 | test_update_simple_field_change | test_allowed_transition[ACTIVE-to-VERIFIED], test_repeated_identical_patch… | – | PR2 | ⟦⟧ |
| FR7 | test_close_active_finding_as_mitigated, recovery tests | test_allowed_transition[*-MITIGATED], test_close_ep_bva, test_repeated_close… | UC3-\*, USE-WF2, USE-KB | PR2, PR8 | ⟦⟧ |
| FR8 | test_close_with_reason_flag | test_allowed_transition[FALSE_POS/OUT_OF_SCOPE/DUPLICATE] | UC4-MAIN, UC4-ALT1, UC4-ALT2 | PR2 | ⟦⟧ |
| FR9 | test_simple_risk_accept_\*, test_risk_unaccept_reactivation_decision, test_process_risk_acceptance_\* | test_patch_decision_table[D3…, D4…], test_allowed_transition[RISK_ACC] | UC6-\* | PR3 | ⟦⟧ |
| FR10 | – | test_allowed_transition[MITIGATED-to-ACTIVE…], test_reopen_after_close_counts_again | UC5-\* | PR1, PR2 | ⟦⟧ |
| FR11 | MCC, MCDC, test_update_patch_defaults_come_from_instance | test_disallowed_transition_is_rejected… (8), test_patch_decision_table | UC4-EXC1, UC6-EXC2, UC5-EXC1 | PR1 | ⟦⟧ |
| FR12 | – | test_access_api (6 tests) | AC-1…AC-6, UC3-ALT2, UC4-EXC2, UC5-EXC2 | PR5 | ⟦⟧ |
| BR1 | test_sla_overflow…, mitigated gate | generated BVA: title 510/511/512, cvssv3 −0.1/0/0.1, 9.9/10/10.1, epss 0.99/1.0/1.01 … | UC2-ALT2, UC2-EXC1/2, UC3-EXC2 | PR4 | ⟦⟧ |
| BR2 | MCC (128) + MC/DC (D1, D2, D4) on 3 implementations; BRM1/BRM2 mutants | decision tables, disallowed transitions | UC1-EXC1, UC4-EXC1, UC5-EXC1 | PR1 | ⟦⟧ |
| BR3 | MC/DC D3, process_risk_acceptance cases | create table (S column), PATCH D3 rules | UC6-EXC1 | PR3 | ⟦⟧ |
| BR4 | helper transition tests, BRM3 mutants | 13 allowed + 8 disallowed transitions | UC3–UC6 | PR2 | ⟦⟧ |
| BR5 | severity/SLA BVA, BRM4 mutants | numerical_severity read-back | UC2 | PR6 | ⟦⟧ |

Coverage summary: requirements with tests 17/17 (12 FR + 5 BR) = 100 % planned;
executed ⟦⟧/17; passed ⟦⟧/17.
