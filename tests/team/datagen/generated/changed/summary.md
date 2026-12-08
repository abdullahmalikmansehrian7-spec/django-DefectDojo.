# Generated test data - DefectDojo Findings API - SQE test subset (WF1 Record a finding, WF2 Triage a finding) 3.5.400-sqe.1+changed
spec sha256 `63b1795687331501...`; totals: {'EP': 219, 'BVA': 57, 'valid': 153, 'invalid': 100, 'fallback': 13, 'empty': 2, 'not_found': 8}

## GET /api/v2/findings/ (findings_list)

| Case | Field | Technique | Partition / boundary | Value | Expected | Rule |
|---|---|---|---|---|---|---|
| findings_list-query-test-001 | test | EP | absent (optional) | "__MISSING__" | valid |  |
| findings_list-query-test-002 | test | EP | existing test id | "{{test}}" | valid |  |
| findings_list-query-test-003 | test | EP | non-existent test id | 999999999 | invalid |  |
| findings_list-query-test-004 | test | EP | wrong type (text) | "abc" | invalid |  |
| findings_list-query-active-005 | active | EP | absent (optional) | "__MISSING__" | valid |  |
| findings_list-query-active-006 | active | EP | true | true | valid |  |
| findings_list-query-active-007 | active | EP | false | false | valid |  |
| findings_list-query-active-008 | active | EP | wrong type (unparseable text) | "maybe" | fallback |  |
| findings_list-query-verified-009 | verified | EP | absent (optional) | "__MISSING__" | valid |  |
| findings_list-query-verified-010 | verified | EP | true | true | valid |  |
| findings_list-query-verified-011 | verified | EP | false | false | valid |  |
| findings_list-query-verified-012 | verified | EP | wrong type (unparseable text) | "maybe" | fallback |  |
| findings_list-query-false_p-013 | false_p | EP | absent (optional) | "__MISSING__" | valid |  |
| findings_list-query-false_p-014 | false_p | EP | true | true | valid |  |
| findings_list-query-false_p-015 | false_p | EP | false | false | valid |  |
| findings_list-query-false_p-016 | false_p | EP | wrong type (unparseable text) | "maybe" | fallback |  |
| findings_list-query-duplicate-017 | duplicate | EP | absent (optional) | "__MISSING__" | valid |  |
| findings_list-query-duplicate-018 | duplicate | EP | true | true | valid |  |
| findings_list-query-duplicate-019 | duplicate | EP | false | false | valid |  |
| findings_list-query-duplicate-020 | duplicate | EP | wrong type (unparseable text) | "maybe" | fallback |  |
| findings_list-query-risk_accepted-021 | risk_accepted | EP | absent (optional) | "__MISSING__" | valid |  |
| findings_list-query-risk_accepted-022 | risk_accepted | EP | true | true | valid |  |
| findings_list-query-risk_accepted-023 | risk_accepted | EP | false | false | valid |  |
| findings_list-query-risk_accepted-024 | risk_accepted | EP | wrong type (unparseable text) | "maybe" | fallback |  |
| findings_list-query-is_mitigated-025 | is_mitigated | EP | absent (optional) | "__MISSING__" | valid |  |
| findings_list-query-is_mitigated-026 | is_mitigated | EP | true | true | valid |  |
| findings_list-query-is_mitigated-027 | is_mitigated | EP | false | false | valid |  |
| findings_list-query-is_mitigated-028 | is_mitigated | EP | wrong type (unparseable text) | "maybe" | fallback |  |
| findings_list-query-severity-029 | severity | EP | absent (optional) | "__MISSING__" | valid | BR5 |
| findings_list-query-severity-030 | severity | EP | enum value Info | "Info" | valid | BR5 |
| findings_list-query-severity-031 | severity | EP | enum value Low | "Low" | valid | BR5 |
| findings_list-query-severity-032 | severity | EP | enum value Medium | "Medium" | valid | BR5 |
| findings_list-query-severity-033 | severity | EP | enum value High | "High" | valid | BR5 |
| findings_list-query-severity-034 | severity | EP | enum value Critical | "Critical" | valid | BR5 |
| findings_list-query-severity-035 | severity | EP | enum: wrong letter case | "info" | empty | BR5 |
| findings_list-query-severity-036 | severity | EP | enum: unknown value | "Severe" | empty | BR5 |
| findings_list-query-severity-037 | severity | EP | enum: empty string | "" | fallback | BR5 |
| findings_list-query-limit-038 | limit | EP | absent (optional) | "__MISSING__" | valid |  |
| findings_list-query-limit-039 | limit | EP | typical value | 2 | valid |  |
| findings_list-query-limit-040 | limit | EP | wrong type (text) | "abc" | fallback |  |
| findings_list-query-limit-041 | limit | BVA | just below minimum (0) | 0 | fallback |  |
| findings_list-query-limit-042 | limit | BVA | at minimum (1) | 1 | valid |  |
| findings_list-query-limit-043 | limit | BVA | just above minimum (2) | 2 | valid |  |
| findings_list-query-limit-044 | limit | EP | far below minimum | -999 | fallback |  |
| findings_list-query-offset-045 | offset | EP | absent (optional) | "__MISSING__" | valid |  |
| findings_list-query-offset-046 | offset | EP | typical value | 1 | valid |  |
| findings_list-query-offset-047 | offset | EP | wrong type (text) | "abc" | fallback |  |
| findings_list-query-offset-048 | offset | BVA | just below minimum (-1) | -1 | fallback |  |
| findings_list-query-offset-049 | offset | BVA | at minimum (0) | 0 | valid |  |
| findings_list-query-offset-050 | offset | BVA | just above minimum (1) | 1 | valid |  |
| findings_list-query-offset-051 | offset | EP | far below minimum | -1000 | fallback |  |

## POST /api/v2/findings/ (findings_create)

| Case | Field | Technique | Partition / boundary | Value | Expected | Rule |
|---|---|---|---|---|---|---|
| findings_create-body-test-001 | test | EP | missing (required) | "__MISSING__" | invalid |  |
| findings_create-body-test-002 | test | EP | null (not nullable) | null | invalid |  |
| findings_create-body-test-003 | test | EP | existing test id | "{{test}}" | valid |  |
| findings_create-body-test-004 | test | EP | non-existent test id | 999999999 | invalid |  |
| findings_create-body-test-005 | test | EP | wrong type (text) | "abc" | invalid |  |
| findings_create-body-title-006 | title | EP | missing (required) | "__MISSING__" | invalid | BR1 |
| findings_create-body-title-007 | title | EP | null (not nullable) | null | invalid | BR1 |
| findings_create-body-title-008 | title | EP | typical text | "SQE generated value SQE " | valid | BR1 |
| findings_create-body-title-009 | title | EP | wrong type (object) | {"x": 1} | invalid | BR1 |
| findings_create-body-title-010 | title | BVA | just below minLength (len 0) | "" | invalid | BR1 |
| findings_create-body-title-011 | title | BVA | at minLength (len 1) | "B" | valid | BR1 |
| findings_create-body-title-012 | title | BVA | just above minLength (len 2) | "BB" | valid | BR1 |
| findings_create-body-title-013 | title | BVA | just below maxLength (len 254) | str(len=254) | valid | BR1 |
| findings_create-body-title-014 | title | BVA | at maxLength (len 255) | str(len=255) | valid | BR1 |
| findings_create-body-title-015 | title | BVA | just above maxLength (len 256) | str(len=256) | invalid | BR1 |
| findings_create-body-title-016 | title | EP | far above maxLength | str(len=1020) | invalid | BR1 |
| findings_create-body-severity-017 | severity | EP | missing (required) | "__MISSING__" | invalid | BR5 |
| findings_create-body-severity-018 | severity | EP | null (not nullable) | null | invalid | BR5 |
| findings_create-body-severity-019 | severity | EP | enum value Info | "Info" | valid | BR5 |
| findings_create-body-severity-020 | severity | EP | enum value Low | "Low" | valid | BR5 |
| findings_create-body-severity-021 | severity | EP | enum value Medium | "Medium" | valid | BR5 |
| findings_create-body-severity-022 | severity | EP | enum value High | "High" | valid | BR5 |
| findings_create-body-severity-023 | severity | EP | enum value Critical | "Critical" | valid | BR5 |
| findings_create-body-severity-024 | severity | EP | enum: wrong letter case | "info" | invalid | BR5 |
| findings_create-body-severity-025 | severity | EP | enum: unknown value | "Severe" | invalid | BR5 |
| findings_create-body-severity-026 | severity | EP | enum: empty string | "" | invalid | BR5 |
| findings_create-body-numerical_severity-027 | numerical_severity | EP | missing (required) | "__MISSING__" | invalid |  |
| findings_create-body-numerical_severity-028 | numerical_severity | EP | null (not nullable) | null | invalid |  |
| findings_create-body-numerical_severity-029 | numerical_severity | EP | typical text | "SQ" | valid |  |
| findings_create-body-numerical_severity-030 | numerical_severity | EP | wrong type (object) | {"x": 1} | invalid |  |
| findings_create-body-numerical_severity-031 | numerical_severity | BVA | just below minLength (len 0) | "" | invalid |  |
| findings_create-body-numerical_severity-032 | numerical_severity | BVA | at minLength (len 1) | "B" | valid |  |
| findings_create-body-numerical_severity-033 | numerical_severity | BVA | just above minLength (len 2) | "BB" | valid |  |
| findings_create-body-numerical_severity-034 | numerical_severity | BVA | just below maxLength (len 3) | "BBB" | valid |  |
| findings_create-body-numerical_severity-035 | numerical_severity | BVA | at maxLength (len 4) | "BBBB" | valid |  |
| findings_create-body-numerical_severity-036 | numerical_severity | BVA | just above maxLength (len 5) | "BBBBB" | invalid |  |
| findings_create-body-numerical_severity-037 | numerical_severity | EP | far above maxLength | "BBBBBBBBBBBBBBBB" | invalid |  |
| findings_create-body-description-038 | description | EP | missing (required) | "__MISSING__" | invalid |  |
| findings_create-body-description-039 | description | EP | null (not nullable) | null | invalid |  |
| findings_create-body-description-040 | description | EP | typical text | "SQE generat" | valid |  |
| findings_create-body-description-041 | description | EP | wrong type (object) | {"x": 1} | invalid |  |
| findings_create-body-description-042 | description | BVA | just below minLength (len 0) | "" | invalid |  |
| findings_create-body-description-043 | description | BVA | at minLength (len 1) | "B" | valid |  |
| findings_create-body-description-044 | description | BVA | just above minLength (len 2) | "BB" | valid |  |
| findings_create-body-cvssv3_score-045 | cvssv3_score | EP | absent (optional) | "__MISSING__" | valid | BR1 |
| findings_create-body-cvssv3_score-046 | cvssv3_score | EP | null (nullable) | null | valid | BR1 |
| findings_create-body-cvssv3_score-047 | cvssv3_score | EP | typical value | 5.05 | valid | BR1 |
| findings_create-body-cvssv3_score-048 | cvssv3_score | EP | wrong type (text) | "abc" | invalid | BR1 |
| findings_create-body-cvssv3_score-049 | cvssv3_score | BVA | just below minimum (0.0) | 0.0 | invalid | BR1 |
| findings_create-body-cvssv3_score-050 | cvssv3_score | BVA | at minimum (0.1) | 0.1 | valid | BR1 |
| findings_create-body-cvssv3_score-051 | cvssv3_score | BVA | just above minimum (0.2) | 0.2 | valid | BR1 |
| findings_create-body-cvssv3_score-052 | cvssv3_score | BVA | just below maximum (9.9) | 9.9 | valid | BR1 |
| findings_create-body-cvssv3_score-053 | cvssv3_score | BVA | at maximum (10.0) | 10.0 | valid | BR1 |
| findings_create-body-cvssv3_score-054 | cvssv3_score | BVA | just above maximum (10.1) | 10.1 | invalid | BR1 |
| findings_create-body-cvssv3_score-055 | cvssv3_score | EP | far below minimum | -99.9 | invalid | BR1 |
| findings_create-body-cvssv3_score-056 | cvssv3_score | EP | far above maximum | 110.0 | invalid | BR1 |
| findings_create-body-epss_score-057 | epss_score | EP | absent (optional) | "__MISSING__" | valid | BR1 |
| findings_create-body-epss_score-058 | epss_score | EP | null (nullable) | null | valid | BR1 |
| findings_create-body-epss_score-059 | epss_score | EP | typical value | 0.5 | valid | BR1 |
| findings_create-body-epss_score-060 | epss_score | EP | wrong type (text) | "abc" | invalid | BR1 |
| findings_create-body-epss_score-061 | epss_score | BVA | just below minimum (-0.01) | -0.01 | invalid | BR1 |
| findings_create-body-epss_score-062 | epss_score | BVA | at minimum (0.0) | 0.0 | valid | BR1 |
| findings_create-body-epss_score-063 | epss_score | BVA | just above minimum (0.01) | 0.01 | valid | BR1 |
| findings_create-body-epss_score-064 | epss_score | BVA | just below maximum (0.99) | 0.99 | valid | BR1 |
| findings_create-body-epss_score-065 | epss_score | BVA | at maximum (1.0) | 1.0 | valid | BR1 |
| findings_create-body-epss_score-066 | epss_score | BVA | just above maximum (1.01) | 1.01 | invalid | BR1 |
| findings_create-body-epss_score-067 | epss_score | EP | far below minimum | -10.0 | invalid | BR1 |
| findings_create-body-epss_score-068 | epss_score | EP | far above maximum | 11.0 | invalid | BR1 |
| findings_create-body-epss_percentile-069 | epss_percentile | EP | absent (optional) | "__MISSING__" | valid | BR1 |
| findings_create-body-epss_percentile-070 | epss_percentile | EP | null (nullable) | null | valid | BR1 |
| findings_create-body-epss_percentile-071 | epss_percentile | EP | typical value | 0.5 | valid | BR1 |
| findings_create-body-epss_percentile-072 | epss_percentile | EP | wrong type (text) | "abc" | invalid | BR1 |
| findings_create-body-epss_percentile-073 | epss_percentile | BVA | just below minimum (-0.01) | -0.01 | invalid | BR1 |
| findings_create-body-epss_percentile-074 | epss_percentile | BVA | at minimum (0.0) | 0.0 | valid | BR1 |
| findings_create-body-epss_percentile-075 | epss_percentile | BVA | just above minimum (0.01) | 0.01 | valid | BR1 |
| findings_create-body-epss_percentile-076 | epss_percentile | BVA | just below maximum (0.99) | 0.99 | valid | BR1 |
| findings_create-body-epss_percentile-077 | epss_percentile | BVA | at maximum (1.0) | 1.0 | valid | BR1 |
| findings_create-body-epss_percentile-078 | epss_percentile | BVA | just above maximum (1.01) | 1.01 | invalid | BR1 |
| findings_create-body-epss_percentile-079 | epss_percentile | EP | far below minimum | -10.0 | invalid | BR1 |
| findings_create-body-epss_percentile-080 | epss_percentile | EP | far above maximum | 11.0 | invalid | BR1 |
| findings_create-body-cwe-081 | cwe | EP | absent (optional) | "__MISSING__" | valid |  |
| findings_create-body-cwe-082 | cwe | EP | null (nullable) | null | valid |  |
| findings_create-body-cwe-083 | cwe | EP | typical value | 1000 | valid |  |
| findings_create-body-cwe-084 | cwe | EP | wrong type (text) | "abc" | invalid |  |
| findings_create-body-cwe-085 | cwe | BVA | just below minimum (-2147483649) | -2147483649 | invalid |  |
| findings_create-body-cwe-086 | cwe | BVA | at minimum (-2147483648) | -2147483648 | valid |  |
| findings_create-body-cwe-087 | cwe | BVA | just above minimum (-2147483647) | -2147483647 | valid |  |
| findings_create-body-cwe-088 | cwe | BVA | just below maximum (2147483646) | 2147483646 | valid |  |
| findings_create-body-cwe-089 | cwe | BVA | at maximum (2147483647) | 2147483647 | valid |  |
| findings_create-body-cwe-090 | cwe | BVA | just above maximum (2147483648) | 2147483648 | invalid |  |
| findings_create-body-cwe-091 | cwe | EP | far below minimum | -2147484648 | invalid |  |
| findings_create-body-cwe-092 | cwe | EP | far above maximum | 2147484647 | invalid |  |
| findings_create-body-active-093 | active | EP | missing (required) | "__MISSING__" | invalid | BR2 |
| findings_create-body-active-094 | active | EP | null (not nullable) | null | invalid | BR2 |
| findings_create-body-active-095 | active | EP | true | true | valid | BR2 |
| findings_create-body-active-096 | active | EP | false | false | valid | BR2 |
| findings_create-body-active-097 | active | EP | wrong type (unparseable text) | "maybe" | invalid | BR2 |
| findings_create-body-verified-098 | verified | EP | missing (required) | "__MISSING__" | invalid | BR2 |
| findings_create-body-verified-099 | verified | EP | null (not nullable) | null | invalid | BR2 |
| findings_create-body-verified-100 | verified | EP | true | true | valid | BR2 |
| findings_create-body-verified-101 | verified | EP | false | false | valid | BR2 |
| findings_create-body-verified-102 | verified | EP | wrong type (unparseable text) | "maybe" | invalid | BR2 |
| findings_create-body-duplicate-103 | duplicate | EP | absent (optional) | "__MISSING__" | valid | BR2 |
| findings_create-body-duplicate-104 | duplicate | EP | null (not nullable) | null | invalid | BR2 |
| findings_create-body-duplicate-105 | duplicate | EP | true | true | valid | BR2 |
| findings_create-body-duplicate-106 | duplicate | EP | false | false | valid | BR2 |
| findings_create-body-duplicate-107 | duplicate | EP | wrong type (unparseable text) | "maybe" | invalid | BR2 |
| findings_create-body-false_p-108 | false_p | EP | absent (optional) | "__MISSING__" | valid | BR2 |
| findings_create-body-false_p-109 | false_p | EP | null (not nullable) | null | invalid | BR2 |
| findings_create-body-false_p-110 | false_p | EP | true | true | valid | BR2 |
| findings_create-body-false_p-111 | false_p | EP | false | false | valid | BR2 |
| findings_create-body-false_p-112 | false_p | EP | wrong type (unparseable text) | "maybe" | invalid | BR2 |
| findings_create-body-risk_accepted-113 | risk_accepted | EP | absent (optional) | "__MISSING__" | valid | BR3 |
| findings_create-body-risk_accepted-114 | risk_accepted | EP | null (not nullable) | null | invalid | BR3 |
| findings_create-body-risk_accepted-115 | risk_accepted | EP | true | true | valid | BR3 |
| findings_create-body-risk_accepted-116 | risk_accepted | EP | false | false | valid | BR3 |
| findings_create-body-risk_accepted-117 | risk_accepted | EP | wrong type (unparseable text) | "maybe" | invalid | BR3 |
| findings_create-body-found_by-118 | found_by | EP | missing (required) | "__MISSING__" | invalid |  |
| findings_create-body-found_by-119 | found_by | EP | empty list | [] | valid |  |
| findings_create-body-found_by-120 | found_by | EP | list with existing test_type id | ["{{test_type}}"] | valid |  |
| findings_create-body-found_by-121 | found_by | EP | list with non-existent test_type id | [999999999] | invalid |  |
| findings_create-body-found_by-122 | found_by | EP | wrong type (scalar text) | "notalist" | invalid |  |

## GET /api/v2/findings/{id}/ (findings_retrieve)

| Case | Field | Technique | Partition / boundary | Value | Expected | Rule |
|---|---|---|---|---|---|---|
| findings_retrieve-path-id-001 | id | EP | existing finding id | "{{finding}}" | valid |  |
| findings_retrieve-path-id-002 | id | EP | non-existent finding id | 999999999 | not_found |  |
| findings_retrieve-path-id-003 | id | EP | wrong type (text) | "abc" | not_found |  |

## PATCH /api/v2/findings/{id}/ (findings_partial_update)

| Case | Field | Technique | Partition / boundary | Value | Expected | Rule |
|---|---|---|---|---|---|---|
| findings_partial_update-body-title-001 | title | EP | absent (optional) | "__MISSING__" | valid | BR1 |
| findings_partial_update-body-title-002 | title | EP | null (not nullable) | null | invalid | BR1 |
| findings_partial_update-body-title-003 | title | EP | typical text | "SQE generated value SQE " | valid | BR1 |
| findings_partial_update-body-title-004 | title | EP | wrong type (object) | {"x": 1} | invalid | BR1 |
| findings_partial_update-body-title-005 | title | BVA | just below minLength (len 0) | "" | invalid | BR1 |
| findings_partial_update-body-title-006 | title | BVA | at minLength (len 1) | "B" | valid | BR1 |
| findings_partial_update-body-title-007 | title | BVA | just above minLength (len 2) | "BB" | valid | BR1 |
| findings_partial_update-body-title-008 | title | BVA | just below maxLength (len 254) | str(len=254) | valid | BR1 |
| findings_partial_update-body-title-009 | title | BVA | at maxLength (len 255) | str(len=255) | valid | BR1 |
| findings_partial_update-body-title-010 | title | BVA | just above maxLength (len 256) | str(len=256) | invalid | BR1 |
| findings_partial_update-body-title-011 | title | EP | far above maxLength | str(len=1020) | invalid | BR1 |
| findings_partial_update-body-severity-012 | severity | EP | absent (optional) | "__MISSING__" | valid | BR5 |
| findings_partial_update-body-severity-013 | severity | EP | null (not nullable) | null | invalid | BR5 |
| findings_partial_update-body-severity-014 | severity | EP | enum value Info | "Info" | valid | BR5 |
| findings_partial_update-body-severity-015 | severity | EP | enum value Low | "Low" | valid | BR5 |
| findings_partial_update-body-severity-016 | severity | EP | enum value Medium | "Medium" | valid | BR5 |
| findings_partial_update-body-severity-017 | severity | EP | enum value High | "High" | valid | BR5 |
| findings_partial_update-body-severity-018 | severity | EP | enum value Critical | "Critical" | valid | BR5 |
| findings_partial_update-body-severity-019 | severity | EP | enum: wrong letter case | "info" | invalid | BR5 |
| findings_partial_update-body-severity-020 | severity | EP | enum: unknown value | "Severe" | invalid | BR5 |
| findings_partial_update-body-severity-021 | severity | EP | enum: empty string | "" | invalid | BR5 |
| findings_partial_update-body-cvssv3_score-022 | cvssv3_score | EP | absent (optional) | "__MISSING__" | valid | BR1 |
| findings_partial_update-body-cvssv3_score-023 | cvssv3_score | EP | null (nullable) | null | valid | BR1 |
| findings_partial_update-body-cvssv3_score-024 | cvssv3_score | EP | typical value | 5.05 | valid | BR1 |
| findings_partial_update-body-cvssv3_score-025 | cvssv3_score | EP | wrong type (text) | "abc" | invalid | BR1 |
| findings_partial_update-body-cvssv3_score-026 | cvssv3_score | BVA | just below minimum (0.0) | 0.0 | invalid | BR1 |
| findings_partial_update-body-cvssv3_score-027 | cvssv3_score | BVA | at minimum (0.1) | 0.1 | valid | BR1 |
| findings_partial_update-body-cvssv3_score-028 | cvssv3_score | BVA | just above minimum (0.2) | 0.2 | valid | BR1 |
| findings_partial_update-body-cvssv3_score-029 | cvssv3_score | BVA | just below maximum (9.9) | 9.9 | valid | BR1 |
| findings_partial_update-body-cvssv3_score-030 | cvssv3_score | BVA | at maximum (10.0) | 10.0 | valid | BR1 |
| findings_partial_update-body-cvssv3_score-031 | cvssv3_score | BVA | just above maximum (10.1) | 10.1 | invalid | BR1 |
| findings_partial_update-body-cvssv3_score-032 | cvssv3_score | EP | far below minimum | -99.9 | invalid | BR1 |
| findings_partial_update-body-cvssv3_score-033 | cvssv3_score | EP | far above maximum | 110.0 | invalid | BR1 |
| findings_partial_update-body-active-034 | active | EP | absent (optional) | "__MISSING__" | valid | BR2 |
| findings_partial_update-body-active-035 | active | EP | null (not nullable) | null | invalid | BR2 |
| findings_partial_update-body-active-036 | active | EP | true | true | valid | BR2 |
| findings_partial_update-body-active-037 | active | EP | false | false | valid | BR2 |
| findings_partial_update-body-active-038 | active | EP | wrong type (unparseable text) | "maybe" | invalid | BR2 |
| findings_partial_update-body-verified-039 | verified | EP | absent (optional) | "__MISSING__" | valid | BR2 |
| findings_partial_update-body-verified-040 | verified | EP | null (not nullable) | null | invalid | BR2 |
| findings_partial_update-body-verified-041 | verified | EP | true | true | valid | BR2 |
| findings_partial_update-body-verified-042 | verified | EP | false | false | valid | BR2 |
| findings_partial_update-body-verified-043 | verified | EP | wrong type (unparseable text) | "maybe" | invalid | BR2 |
| findings_partial_update-body-duplicate-044 | duplicate | EP | absent (optional) | "__MISSING__" | valid | BR2 |
| findings_partial_update-body-duplicate-045 | duplicate | EP | null (not nullable) | null | invalid | BR2 |
| findings_partial_update-body-duplicate-046 | duplicate | EP | true | true | valid | BR2 |
| findings_partial_update-body-duplicate-047 | duplicate | EP | false | false | valid | BR2 |
| findings_partial_update-body-duplicate-048 | duplicate | EP | wrong type (unparseable text) | "maybe" | invalid | BR2 |
| findings_partial_update-body-false_p-049 | false_p | EP | absent (optional) | "__MISSING__" | valid | BR2 |
| findings_partial_update-body-false_p-050 | false_p | EP | null (not nullable) | null | invalid | BR2 |
| findings_partial_update-body-false_p-051 | false_p | EP | true | true | valid | BR2 |
| findings_partial_update-body-false_p-052 | false_p | EP | false | false | valid | BR2 |
| findings_partial_update-body-false_p-053 | false_p | EP | wrong type (unparseable text) | "maybe" | invalid | BR2 |
| findings_partial_update-body-out_of_scope-054 | out_of_scope | EP | absent (optional) | "__MISSING__" | valid |  |
| findings_partial_update-body-out_of_scope-055 | out_of_scope | EP | null (not nullable) | null | invalid |  |
| findings_partial_update-body-out_of_scope-056 | out_of_scope | EP | true | true | valid |  |
| findings_partial_update-body-out_of_scope-057 | out_of_scope | EP | false | false | valid |  |
| findings_partial_update-body-out_of_scope-058 | out_of_scope | EP | wrong type (unparseable text) | "maybe" | invalid |  |
| findings_partial_update-body-risk_accepted-059 | risk_accepted | EP | absent (optional) | "__MISSING__" | valid | BR3 |
| findings_partial_update-body-risk_accepted-060 | risk_accepted | EP | null (not nullable) | null | invalid | BR3 |
| findings_partial_update-body-risk_accepted-061 | risk_accepted | EP | true | true | valid | BR3 |
| findings_partial_update-body-risk_accepted-062 | risk_accepted | EP | false | false | valid | BR3 |
| findings_partial_update-body-risk_accepted-063 | risk_accepted | EP | wrong type (unparseable text) | "maybe" | invalid | BR3 |
| findings_partial_update-path-id-064 | id | EP | existing finding id | "{{finding}}" | valid |  |
| findings_partial_update-path-id-065 | id | EP | non-existent finding id | 999999999 | not_found |  |
| findings_partial_update-path-id-066 | id | EP | wrong type (text) | "abc" | not_found |  |

## DELETE /api/v2/findings/{id}/ (findings_destroy)

| Case | Field | Technique | Partition / boundary | Value | Expected | Rule |
|---|---|---|---|---|---|---|
| findings_destroy-path-id-001 | id | EP | existing finding id | "{{finding}}" | valid |  |
| findings_destroy-path-id-002 | id | EP | non-existent finding id | 999999999 | not_found |  |
| findings_destroy-path-id-003 | id | EP | wrong type (text) | "abc" | not_found |  |

## POST /api/v2/findings/{id}/close/ (findings_close_create)

| Case | Field | Technique | Partition / boundary | Value | Expected | Rule |
|---|---|---|---|---|---|---|
| findings_close_create-body-is_mitigated-001 | is_mitigated | EP | absent (optional) | "__MISSING__" | valid |  |
| findings_close_create-body-is_mitigated-002 | is_mitigated | EP | null (not nullable) | null | invalid |  |
| findings_close_create-body-is_mitigated-003 | is_mitigated | EP | true | true | valid |  |
| findings_close_create-body-is_mitigated-004 | is_mitigated | EP | false | false | valid |  |
| findings_close_create-body-is_mitigated-005 | is_mitigated | EP | wrong type (unparseable text) | "maybe" | invalid |  |
| findings_close_create-body-mitigated-006 | mitigated | EP | absent (optional) | "__MISSING__" | valid |  |
| findings_close_create-body-mitigated-007 | mitigated | EP | null (not nullable) | null | invalid |  |
| findings_close_create-body-mitigated-008 | mitigated | EP | valid date-time | "2026-11-15T10:30:00Z" | valid |  |
| findings_close_create-body-mitigated-009 | mitigated | EP | invalid date-time (month 13) | "2026-13-45T25:00:00Z" | invalid |  |
| findings_close_create-body-false_p-010 | false_p | EP | absent (optional) | "__MISSING__" | valid |  |
| findings_close_create-body-false_p-011 | false_p | EP | null (not nullable) | null | invalid |  |
| findings_close_create-body-false_p-012 | false_p | EP | true | true | valid |  |
| findings_close_create-body-false_p-013 | false_p | EP | false | false | valid |  |
| findings_close_create-body-false_p-014 | false_p | EP | wrong type (unparseable text) | "maybe" | invalid |  |
| findings_close_create-body-out_of_scope-015 | out_of_scope | EP | absent (optional) | "__MISSING__" | valid |  |
| findings_close_create-body-out_of_scope-016 | out_of_scope | EP | null (not nullable) | null | invalid |  |
| findings_close_create-body-out_of_scope-017 | out_of_scope | EP | true | true | valid |  |
| findings_close_create-body-out_of_scope-018 | out_of_scope | EP | false | false | valid |  |
| findings_close_create-body-out_of_scope-019 | out_of_scope | EP | wrong type (unparseable text) | "maybe" | invalid |  |
| findings_close_create-body-duplicate-020 | duplicate | EP | absent (optional) | "__MISSING__" | valid |  |
| findings_close_create-body-duplicate-021 | duplicate | EP | null (not nullable) | null | invalid |  |
| findings_close_create-body-duplicate-022 | duplicate | EP | true | true | valid |  |
| findings_close_create-body-duplicate-023 | duplicate | EP | false | false | valid |  |
| findings_close_create-body-duplicate-024 | duplicate | EP | wrong type (unparseable text) | "maybe" | invalid |  |
| findings_close_create-body-note-025 | note | EP | absent (optional) | "__MISSING__" | valid |  |
| findings_close_create-body-note-026 | note | EP | null (not nullable) | null | invalid |  |
| findings_close_create-body-note-027 | note | EP | typical text | "SQE generat" | valid |  |
| findings_close_create-body-note-028 | note | EP | wrong type (object) | {"x": 1} | invalid |  |
| findings_close_create-path-id-029 | id | EP | existing finding id | "{{finding}}" | valid |  |
| findings_close_create-path-id-030 | id | EP | non-existent finding id | 999999999 | not_found |  |
| findings_close_create-path-id-031 | id | EP | wrong type (text) | "abc" | not_found |  |
