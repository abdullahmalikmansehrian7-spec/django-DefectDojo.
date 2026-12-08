# 1. System, scope and test basis

## 1.1 Selected system

| Item | Value |
|---|---|
| MIS | DefectDojo — open-source vulnerability / security-findings management system (web UI + REST API v2 + PostgreSQL) |
| Upstream | https://github.com/DefectDojo/django-DefectDojo |
| Licence | BSD 3-Clause (`LICENSE.md`, © 2015-2023 DefectDojo Inc.) |
| Baseline commit | `e124099062ddb7fc91d2121071cac15875eace69` — merge of `release/merge-dev-into-master-3.5.400`, 30 Nov 2026, `dojo.__version__ = "3.5.400"` |
| Stack | Python 3.14, Django 5.2.17, Django REST Framework 3.18.3, PostgreSQL 18, Valkey, Celery, nginx (Docker Compose) |
| Module under test | **Findings** (`dojo/finding/`, `dojo/risk_acceptance/`) |
| Our fork | ⟦FORK URL — public GitHub link⟧, branch `sqe-main` created from the baseline commit (tag `sqe-baseline`) |

Why it fits the brief: browser interface (Django templates), an HTTP API for both workflows
(`/api/v2/findings/…`), persistent storage (PostgreSQL), and testable Python source with explicit
validators, serializers and authorization code.

## 1.2 The two related workflows

| | WF1 — Record a finding | WF2 — Triage a finding |
|---|---|---|
| Starting condition | A product with an engagement and a test exists; the test has 0 findings; the user is staff or an authorized member of the product. | WF1 has produced an **active** finding in that test. |
| User action | Submit a finding (title, severity, description, CVSS score, status flags) through *Add Finding* (`/test/{id}/add_findings`) or `POST /api/v2/findings/`. | Verify, close as mitigated (with a reason), mark false positive / out of scope / duplicate, accept the risk, or reopen — through the finding page / close form / edit form or `PATCH /api/v2/findings/{id}/`, `POST /api/v2/findings/{id}/close/`. |
| Expected outcome | Finding persisted as active, `numerical_severity` derived (High → S1), SLA expiry date set (High → +30 days), the test's open-finding count +1. Invalid input rejected with a field message and nothing stored. | The finding moves to the requested state (e.g. inactive + mitigated + mitigated date/by + closing note), the open-finding count −1; a forbidden combination is rejected with a message and the stored state is unchanged. |

**Shared record:** the `Finding` row — WF1 creates it and sets its status flags; WF2 reads and changes
`active`, `verified`, `is_mitigated`, `mitigated`, `false_p`, `out_of_scope`, `duplicate`,
`risk_accepted`. Both workflows read the derived value **"open findings of the test"**
(`GET /api/v2/findings/?test={id}&active=true` → `count`), which WF1 increments and WF2 decrements.

| Record / value | WF1 | WF2 |
|---|---|---|
| `Finding` (status flags, severity, numerical_severity, sla_expiration_date) | creates | reads, changes |
| `Notes` linked to the finding | – | creates (closing reason, risk-acceptance note) |
| `Product.enable_simple_risk_acceptance` | reads (BR3 at create) | reads (BR3) |
| `SLA_Configuration` of the product | reads (BR5) | reads (BR5 on reclassify) |
| Open-finding count of the test | increments | decrements / increments on reopen |

## 1.3 Functional requirements

| ID | WF | Requirement | Source |
|---|---|---|---|
| FR1 | WF1 | A staff user or a member of the product can record a finding with title, severity, description and status flags (UI form and API). | docs *Creating Findings Manually*; `dojo/test/ui/views.py` AddFindingView; `FindingCreateSerializer` |
| FR2 | WF1 | The system derives the numerical severity (S0–S4) from the severity and sets the SLA expiration date from the product's SLA configuration. | `Finding.get_numerical_severity`, `Finding._set_sla_expiration_date` |
| FR3 | WF1 | Input limits are enforced (BR1); an invalid value is rejected with a message naming the field and no finding is stored. | model validators, DRF field mapping |
| FR4 | WF1 | Contradictory status combinations (BR2) and a risk-accepted finding in a product without simple risk acceptance (BR3) are rejected at creation. | `FindingCreateSerializer.validate`, `AddFindingForm.clean` |
| FR5 | WF1 | A new finding is listed in its test and counted in the test's open findings. | docs *Finding Status Definitions* ("Open Findings") |
| FR6 | WF2 | A user with edit permission can verify a finding. | docs *Finding Status Definitions* (Verified) |
| FR7 | WF2 | A user can close a finding as mitigated; the UI requires a closing reason (≤ 2400 characters); the finding becomes inactive with mitigated date and user recorded. | `CloseFindingForm`, `finding_helper.close_finding` |
| FR8 | WF2 | A user can close a finding as false positive, out of scope or duplicate. | `CloseFindingForm`, docs (False Positive, Out Of Scope) |
| FR9 | WF2 | A user can accept the risk of a finding when the product enables simple risk acceptance; unaccepting re-activates it unless it is mitigated, false positive or out of scope. | docs *Risk Acceptance* (Simple); `ra_helper.simple_risk_accept/risk_unaccept` |
| FR10 | WF2 | A user can reopen a closed finding (active again, mitigation cleared, risk acceptance removed). | `reopen_finding` |
| FR11 | WF2 | A forbidden transition is rejected with a message and leaves the stored state unchanged. | `FindingSerializer.validate`, `FindingForm.clean` |
| FR12 | both | Only staff users may delete findings; non-staff users act only on products where they are authorized. | `dojo/authorization/authorization.py` |

WF1: FR1–FR5 (5) · WF2: FR6–FR11 (6) · shared: FR12 → 12 requirements (brief: ≥ 8, ≥ 3 per workflow).

## 1.4 Business rules

| ID | Type required by the brief | Rule | Implemented in |
|---|---|---|---|
| **BR1** | **boundary / limit** | CVSS v3 (and v4) score ∈ [0.0, 10.0]; EPSS score and percentile ∈ [0.0, 1.0]; title ≤ 511 characters; closing reason 1–2400 characters (UI). | `Finding` field validators, `CloseFindingForm.entry` |
| **BR2** | **decision with ≥ 2 Boolean conditions** | A finding may not be (active OR verified) AND duplicate (D1); not false positive AND verified (D2); not active AND risk accepted (D4). | `services._validate_status_invariants`, both v2 serializers, UI forms |
| **BR3** | decision + **change of state** | Simple risk acceptance (state → Risk Accepted) is allowed only when the product enables it AND the finding is not already accepted (D3) AND the finding is not active. | `_validate_status_invariants` (D3), `_process_risk_acceptance`, `simple_risk_accept` |
| **BR4** | **rule governing a change of state** | Lifecycle: Active ↔ Verified; Active/Verified → Mitigated / False Positive / Out of Scope / Duplicate (close); Active → Risk Accepted (inactive); Risk Accepted → Active only if NOT mitigated AND NOT false_p AND NOT out_of_scope; closed → Active (reopen). Every transition must preserve BR2. | `close_finding`, `risk_unaccept`, `reopen_finding`, serializers |
| BR5 | classification + limit | Severity ∈ {Info, Low, Medium, High, Critical} → S4…S0; SLA days Critical 7, High 30, Medium 90, Low 120 (enforced per severity, none for Info). | `get_numerical_severity`, `_set_sla_expiration_date`, `SLA_Configuration` |

## 1.5 User roles

The open-source authorization model at this commit (`dojo/authorization/authorization.py`) no longer
uses Reader/Writer/Maintainer/Owner; it grants by `is_superuser`, `is_staff`, and membership in
`Product.authorized_users`.

| Role | Test account | View / add / edit findings | Delete findings | Products |
|---|---|---|---|---|
| R1 Security lead (staff) | `sqe_staff` (`is_staff=True`) | yes | **yes** | all |
| R2 Product analyst (member) | `sqe_member` (non-staff, authorized on *SQE-Product-RA-On* and *-Off*) | yes | **no** (403) | authorized only (others → 404) |
| control: outsider | `sqe_outsider` (non-staff, no membership) | no | no | none |

## 1.6 Test basis and justified assumptions

Sources: the repository documentation (`docs/content/triage_findings/findings_workflows/*.md`:
finding status definitions, creating/editing findings, risk acceptance), the source at the baseline
commit, and the generated API schema (`python manage.py spectacular`). Where they are silent we test
against these recorded assumptions:

| ID | Assumption | Justification |
|---|---|---|
| A1 | The UI must apply the same 511-character title limit as the API and reject, not truncate. | Model `max_length=511`; API rejects 512; silent truncation loses data. |
| A2 | Every state change, including UI *reopen*, preserves BR2 (no active duplicate). | BR2 is enforced on every other path (API, edit form, close). |
| A3 | Repeating a close request is idempotent: same state, mitigation date unchanged, no duplicate note. | Clients retry on timeouts; HTTP retry safety. |
| A4 | A retried create does not leave two active identical findings. | Docs describe deduplication as the mechanism to avoid duplicate active findings. |
| A5 | A failure in a dependency during close leaves no partial record (no orphan note). | Atomicity of a single user action. |
| A6 | A rejection message states what is wrong and how to correct it. | Usability requirement (ISO 9241-110 error tolerance). |

## 1.7 Baseline, installation and reset

```bash
git clone https://github.com/DefectDojo/django-DefectDojo && cd django-DefectDojo
git checkout e124099062ddb7fc91d2121071cac15875eace69
git switch -c sqe-main && git tag sqe-baseline     # baseline saved in Git, pushed to our fork
tests/team/setup/start.sh   # docker compose build (from this commit) + up -d + wait + seed
tests/team/setup/reset.sh   # delete all SQE-* data, re-seed, rotate tokens -> tests/team/setup/.seed.json
docker compose down -v      # full teardown (drops the database volume)
```
Synthetic data only (`tests/team/setup/seed.py`): one product type, three products
(*RA-On* with simple risk acceptance, *RA-Off* without, *Hidden* for access-control negatives), each
with an engagement and a test, an SLA configuration (7/30/90/120 days), and the three accounts above.
