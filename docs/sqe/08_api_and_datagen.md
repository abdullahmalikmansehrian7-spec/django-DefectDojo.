# 8. API and integration testing, automated test-data generation (owner: M2)

## 8.1 OpenAPI specification
`tests/team/datagen/openapi/findings-api.yaml` (OpenAPI 3.0.3) covers the five operations of the two
workflows: list (`GET /api/v2/findings/`), create (`POST`), retrieve, partial update (`PATCH`), delete
and close (`POST /{id}/close/`). Constraints come from the source (model validators, DRF field mapping,
filter classes) and were cross-checked against the project's own schema (`manage.py spectacular`).
Extensions: `x-rule` (business rule), `x-bva-step`, `x-ref` (foreign key resolved from the seed),
`x-invalid-expected` (`fallback` / `empty` where the server ignores or applies an invalid value instead
of rejecting it — documented as weaknesses API-W3/W4 rather than hidden).

## 8.2 Generator
`tests/team/datagen/generate.py` reads the spec and writes `generated/test_data.json` (+ `summary.md`).
For each field of each operation: EP classes (missing/absent, null, every enum value, wrong case,
unknown, empty, wrong type, existing / non-existent reference, valid/invalid format) and 3-point BVA at
every limit (min−step, min, min+step, max−step, max, max+step) — one changed field per case on a base
payload chosen so single-field changes never trigger the multi-field rules (those are covered by the
decision tables). Current output (run in this repository): **276 cases — 219 EP, 57 BVA; 153 valid,
100 invalid, 13 fallback, 2 empty, 8 not-found** across 6 operations. The API tests read only this file;
CI regenerates it and fails if it differs from the committed copy.

## 8.3 Regeneration after changing two constraints
`tests/team/datagen/regen_demo.sh` applies `changes/two-constraints.yaml` — C1 title `maxLength`
511 → 255, C2 `cvssv3_score.minimum` 0.0 → 0.1 (create and PATCH) — regenerates and diffs:
18 cases change value (BVA points move to 254/255/256 and 0.0/0.1/0.2, typical and "far" values follow),
and 4 cases flip expectation against a server that still implements the old rule
(title of 256 characters and CVSS 0.0, on create and PATCH) — those API tests fail until the server
changes, which is the intended signal. Output: `generated/changed/DIFF.md`.

## 8.4 API and integration test suites (`tests/team/api/`)
| File | Technique | Cases |
|---|---|---|
| `test_ep_bva_generated.py` | EP + 3-point BVA on every input, generated data, read-back after success and after rejection | 1 per generated case |
| `test_decision_tables_api.py` | decision table BR2/BR3: full 64-rule table on create, 9 rules on PATCH | 73 |
| `test_state_transitions_api.py` | state transition BR4: 13 allowed + 8 disallowed (≥ 1 from every state) | 22 |
| `test_cross_workflow_and_repeat.py` | WF1→WF2 shared record and open count; repeated PATCH / close / create | 7 |
| `test_access_api.py` | role decisions over the API | 6 |

## 8.5 API coverage criteria (`api_coverage.py`, report `reports/api-coverage.md`)
Path, operation, parameter, parameter-value (all enum/boolean values of parameters and body fields),
request content-type, status-code class (2xx and 4xx per operation), status-code (every documented
code observed), response-body-property coverage — targets 100 %.
Result: ⟦RESULT table⟧.

## 8.6 Endpoint weaknesses
See §12.3 (API-W1 … API-W6), each with test evidence, severity, risk and fix.
