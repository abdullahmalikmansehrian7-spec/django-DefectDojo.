# Custom business-rule mutants: 9/13 killed (69.2%)

| Mutant | Operator | Function | Line | Mutation | Status |
|---|---|---|---:|---|---|
| selftest.toy_rules-BRM1-001 | BRM1-ConditionDrop | check_ticket | 9 | drop operand `open_ or approved` from `(open_ or approved) and blocked` | survived |
| selftest.toy_rules-BRM1-002 | BRM1-ConditionDrop | check_ticket | 9 | drop operand `blocked` from `(open_ or approved) and blocked` | killed |
| selftest.toy_rules-BRM1-003 | BRM1-ConditionDrop | check_ticket | 9 | drop operand `open_` from `open_ or approved` | killed |
| selftest.toy_rules-BRM1-004 | BRM1-ConditionDrop | check_ticket | 9 | drop operand `approved` from `open_ or approved` | killed |
| selftest.toy_rules-BRM1-005 | BRM1-ConditionDrop | check_ticket | 11 | drop operand `waived` from `waived and (not approved)` | killed |
| selftest.toy_rules-BRM1-006 | BRM1-ConditionDrop | check_ticket | 11 | drop operand `not approved` from `waived and (not approved)` | killed |
| selftest.toy_rules-BRM1-007 | BRM1-ConditionDrop | check_ticket | 11 | drop `not` in `not approved` | killed |
| selftest.toy_rules-BRM2-008 | BRM2-RuleOrderSwap | check_ticket | 9 | swap guard `if (open_ or approved) and blocked` with `if waived and (not approved)` | survived |
| selftest.toy_rules-BRM3-009 | BRM3-StatusFlagFlip | close_ticket | 16 | `ticket.active = False` -> `ticket.active = True` | killed |
| selftest.toy_rules-BRM3-010 | BRM3-StatusFlagFlip | close_ticket | 17 | `ticket.is_mitigated = True` -> `ticket.is_mitigated = False` | survived |
| selftest.toy_rules-BRM4-011 | BRM4-SeverityMapShift | priority_code | 22 | return 'S0' -> return 'S1' | killed |
| selftest.toy_rules-BRM4-012 | BRM4-SeverityMapShift | priority_code | 24 | return 'S1' -> return 'S2' | survived |
| selftest.toy_rules-BRM4-013 | BRM4-SeverityMapShift | priority_code | 25 | return 'S5' -> return 'S4' | killed |
