# 12. Defect management, endpoint weaknesses and root-cause analysis

## 12.1 Process
Defects are GitHub Issues in our fork created from `.github/ISSUE_TEMPLATE/defect.yml` with labels
`severity:{critical,major,minor,trivial}`, `priority:{P1,P2,P3}`, `status:{new,triaged,in-progress,fixed,verified,closed,reopened}`,
`category:{validation,state-rule,atomicity,api-contract,access-control,usability,accessibility,security-config,performance}`
and `risk:PRx`. Triage (weekly, all members) decides **fix now / fix later / won't fix / not a defect**
and records it in the issue. A test that exposes an open, triaged defect is marked
`xfail(strict=True, reason="DEF-xx")` (Playwright: `test.fail()`), so the gate stays green while the
defect is visible and turns red when the defect is fixed without removing the marker.
Reopen rate = reopened ÷ fixed (GQM, section 14).

Severity: Critical = data loss/security breach in a main flow; Major = wrong result in a main flow, no
workaround; Minor = wrong result with workaround or cosmetic-functional; Trivial = cosmetic.
Priority: P1 fix before release, P2 fix in next iteration, P3 backlog.

## 12.2 Defect log

The entries below were **identified by source review** of the baseline commit; each names the test
that confirms or refutes it. Only defects confirmed by a test run are opened as issues and counted
in the Pareto analysis and GQM metrics. ⟦Fill "Confirmed" and the issue number after the run.⟧

| ID | Summary | Where (source) | Exposing test | Sev | Prio | Category | Risk | Confirmed / issue |
|---|---|---|---|---|---|---|---|---|
| DEF-01 | UI accepts titles of 512–1000 characters and silently truncates them to 511 (API rejects > 511) | `AddFindingForm`/`FindingForm` `max_length=1000` vs model `max_length=511`; `Finding.persisted_title` cuts | UC2-EXC2 | Major | P2 | validation | PR4 | ⟦⟧ |
| DEF-02 | Severity field errors give the wrong guidance: required → "Select valid choice: In Progress, On Hold, Completed"; invalid → "Low,Medium,High" (omits Critical, Info) | `dojo/finding/ui/forms.py` `severity` `error_messages` | crafted POST in usability review | Minor | P3 | usability | PR9 | ⟦⟧ |
| DEF-03 | Creating a finding with `mitigated` is always rejected, even for a superuser with `DD_EDITABLE_MITIGATED_DATA=True` | `FindingCreateSerializer.validate`: `getattr(getattr(self.context, "request", None), "user", None)` — `context` is a dict, so the user is always `None` | `test_def03_create_serializer_lets_allowed_superuser_set_mitigated` | Major | P2 | api-contract | PR4 | ⟦⟧ — **documented fix PR** |
| DEF-04 | Reopening a finding that was closed as *duplicate* (or *false positive*) makes it active while still duplicate — BR2 violated, finding counted as open | `reopen_finding` sets `active=True` without clearing `duplicate`/`false_p`/`out_of_scope` and without the BR2 check | UC5-EXC1 | Major | P1 | state-rule | PR1 | ⟦⟧ — RCA 1 |
| DEF-05 | A dependency failure while closing leaves an orphan closing note; the retry adds a second identical note | `close_finding` creates the note before `_save_finding_with_jira_sync`; no transaction (`ATOMIC_REQUESTS` off) | `test_close_survives_dependency_outage…` | Major | P2 | atomicity | PR8 | ⟦⟧ — RCA 2 |
| DEF-06 | Repeating `POST /findings/{id}/close/` rewrites the mitigation date and duplicates the note | `FindingViewSet.close` has no "already closed" check | `test_repeated_close_keeps_state…` | Minor | P3 | atomicity | PR8 | ⟦⟧ |

## 12.3 Endpoint weaknesses (API)

| ID | Weakness | Evidence (test) | Severity | Risk | Recommended fix |
|---|---|---|---|---|---|
| API-W1 | `POST /findings/` is not idempotent (no Idempotency-Key; deduplication off by default) — a client retry creates a second active finding | `test_repeated_create_does_not_create_duplicate_active_findings` | Major | PR8 | accept an `Idempotency-Key` header or enable hash-code deduplication for manual findings |
| API-W2 | `numerical_severity` is required in the request but ignored and recomputed from `severity` | `test_create_ep_bva` (numerical_severity cases) | Minor | PR4 | make it read-only in `FindingCreateSerializer` |
| API-W3 | `limit` has no upper bound and invalid values silently fall back to 25 | `test_list_query_ep_bva[limit…]` | Major | PR7, PR10 | set `max_limit` on the paginator; reject invalid values with 400 |
| API-W4 | Invalid boolean filters are ignored and unknown `severity` returns an empty page instead of 400 | `test_list_query_ep_bva[…maybe…]`, `[severity…Severe]` | Minor | PR4 | `ChoiceFilter`/strict boolean parsing |
| API-W5 | Close: `mitigated` sent by a user who may not edit it is silently ignored; the API does not require the closing reason the UI requires | `test_close_ep_bva[mitigated…]`, `[note absent]` | Minor | PR2 | return 400 for ignored fields; same note rule as the UI |
| API-W6 | Unauthenticated requests get 403 instead of 401 + `WWW-Authenticate` | `test_anonymous_is_rejected` | Trivial | PR10 | put token authentication first in `DEFAULT_AUTHENTICATION_CLASSES` |

## 12.4 Root-cause analysis 1 — DEF-04 (reopen creates an active duplicate)

**5 Whys**
1. Why is a duplicate finding active after reopen? `reopen_finding` sets `active=True` and leaves `duplicate=True`.
2. Why does it not clear or check the flag? The view mutates fields directly and calls `finding.save()`; the BR2 checks live in serializers/forms, not in the model or a service the view calls.
3. Why are the rules not in one place? BR2 is copied into five implementations (two serializers, two forms, the v3 service) and the UI status actions (reopen, simple accept) were written as small views outside that flow.
4. Why did no test catch it? Upstream tests cover the serializers' validation, not the cross-path invariant "every state change keeps BR2".
5. Why was that invariant never specified? The documentation describes statuses individually but no state model with allowed transitions.

**Fishbone (cause → effect "active duplicate after reopen")**

![Fishbone DEF-04](img/fishbone_def04.png)

**Corrective action:** in `reopen_finding` clear `duplicate`/`false_p`/`out_of_scope` (or refuse to
reopen a duplicate) and call `services._validate_status_invariants` before saving; regression test UC5-EXC1.
**Preventive action:** enforce BR2 at the model level (`Finding.clean()` / DB check constraint
`NOT (active AND duplicate)`), keep one rule implementation, and add the state-transition suite
(`tests/team/api/test_state_transitions_api.py`) to CI.

## 12.5 Root-cause analysis 2 — DEF-05 (orphan / duplicate closing note)

**5 Whys**
1. Why is there a closing note on a finding that is still open? The note is written before the finding save, and the save failed.
2. Why was the note not rolled back? `close_finding` runs without a transaction (`ATOMIC_REQUESTS=False`), so each write commits on its own.
3. Why is it ordered note-first? The helper needs the note object to pass it to the JIRA comment sync inside the save step.
4. Why does a JIRA failure abort the database write at all? JIRA lookup happens inside `_save_finding_with_jira_sync` before `finding.save()`, coupling an external call to the persistence step.
5. Why was this not detected? No test injects dependency failures; integrations are mocked to succeed.

![Fishbone DEF-05](img/fishbone_def05.png)

**Corrective action:** wrap note creation + status update in `transaction.atomic()` and run JIRA
sync with `transaction.on_commit`; make close idempotent (no second note when already closed with the same reason).
**Preventive action:** failure-injection tests for every state-changing helper in CI (pattern of
`tests/team/recovery/`), and a review checklist item "external calls after commit".

## 12.6 Pareto by category
`python tests/team/tools/pareto.py docs/sqe/defects.csv docs/sqe/img/pareto.png` from the
confirmed defects, endpoint weaknesses and accessibility issues (one row per confirmed item).
⟦RESULT: insert chart; name the categories that make up ~80 %⟧
