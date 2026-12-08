# 6. Use-case specifications (derived from FR1–FR12) and their automation

Actors: **Security lead** (R1, staff), **Product analyst** (R2, product member). Every flow is
automated in Playwright (`tests/team/e2e/specs/ucN-*.spec.js`, test id = flow id) and asserts the
message shown AND the postcondition read back through the API.

## UC1 Record a finding manually — owner M1 — FR1, FR2, FR4, FR5; BR2, BR5
**Pre:** user logged in, may add findings to the test; test exists. **Trigger:** *Add Finding*.
**Main (UC1-MAIN):** 1 open `/test/{id}/add_findings` 2 enter title, severity High, description 3 keep
Active 4 *Finished* 5 system validates, stores, derives S1 and SLA (+30 d) 6 shows "Finding added
successfully." and lists the finding.
**Post:** finding active, severity High, numerical severity S1, SLA date set, open count +1.
**Alternatives:** ALT1 *Add Another Finding* — stored, form shown again empty. ALT2 record inactive
and unverified (Info) — stored inactive, no SLA date.
**Exceptions:** EXC1 Active + Duplicate checked → "Duplicate findings cannot be verified or active",
nothing stored. EXC2 description empty → blocked before submit with "Please fill in all the required
fields", nothing stored.

## UC2 Reclassify a finding — owner M1 — FR2, FR3; BR1, BR5
**Pre:** active finding (High). **Main:** edit → severity Critical → *Finished* → "Finding saved
successfully."; **Post:** S0, SLA date = date + 7 d.
**ALT1** severity Info → S4, SLA date cleared. **ALT2** CVSS 10.0 (upper bound) accepted.
**EXC1** CVSS 10.1 → browser validation message names the limit; not saved.
**EXC2** title of 600 characters → expected (A1): rejected with a message, old title kept.

## UC3 Close a finding as mitigated — owner M2 — FR7, FR5; BR1, BR4
**Pre:** active finding. **Main:** `/finding/{id}/close` → reason → *Close Finding* → redirected to the
test with "Finding closed."; **Post:** inactive, is_mitigated, mitigated date set, note stored.
**ALT1** started from the finding page menu. **ALT2** performed by the product analyst (R2); mitigated_by = R2.
**EXC1** whitespace-only reason → "The reason for closing a finding is required, please use the text
area below…"; still active. **EXC2** reason of 2401 characters → max-length message; still active.

## UC4 Classify as false positive / out of scope — owner M2 — FR8, FR11, FR12; BR2, BR4
**Main:** close with *False Positive* → false_p, inactive. **ALT1** via Edit Finding (uncheck Active,
Verified; check False Positive). **ALT2** close as *Out of Scope*.
**EXC1** verified + false positive in edit form → "False positive findings cannot be verified.", unchanged.
**EXC2** outsider opens the close form of a hidden product → 403/404, unchanged.

## UC5 Reopen a closed finding — owner M3 — FR10, FR11; BR2, BR4
**Pre:** mitigated finding. **Main:** finding menu → *Open Finding* → "Finding Reopened."; **Post:** active,
not mitigated, mitigation date cleared.
**ALT1** reopen then close again. **ALT2** reopening a risk-accepted, mitigated finding removes the acceptance.
**EXC1** finding closed as duplicate → after reopen BR2 must still hold (A2: no active duplicate).
**EXC2** outsider cannot view or POST reopen → 403/404, unchanged.

## UC6 Accept the risk of a finding — owner M3 — FR9, FR11; BR3, BR4
**Pre:** active finding in a product with simple risk acceptance. **Main:** menu → *Accept Risk* →
"Finding risk accepted."; **Post:** risk_accepted, inactive.
**ALT1** *Unaccept Risk* → re-activated. **ALT2** accept through Edit Finding (uncheck Active, check Risk Accepted).
**EXC1** product without simple risk acceptance → no menu item, no checkbox, unchanged.
**EXC2** Active and Risk Accepted both checked → "Active findings cannot be risk accepted.", unchanged.

| UC | Flows automated | Usability/a11y screen | Results |
|---|---|---|---|
| UC1 | MAIN, ALT1, ALT2, EXC1, EXC2 | add finding | ⟦RESULT pass/fail per flow⟧ |
| UC2 | 5 | edit finding | ⟦⟧ |
| UC3 | 5 | close finding (fixed screen) | ⟦⟧ |
| UC4 | 5 | close / edit finding | ⟦⟧ |
| UC5 | 5 | view finding | ⟦⟧ |
| UC6 | 5 | view finding | ⟦⟧ |
