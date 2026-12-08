"""
Cross-workflow (integration) checks on the shared record and repeated-request checks.

Shared record: the Finding row (status flags) and the derived "open findings" count of
the test/product. WF1 creates it, WF2 changes it, and both read it back.
"""
from __future__ import annotations

import pytest

from api_helpers import count_findings, read_finding, unique_title


@pytest.mark.cross
def test_wf1_then_wf2_updates_shared_open_count(staff, seed, make_finding):
    test_id = seed["products"]["ra_on"]["test"]
    open_before = count_findings(staff, test_id, active="true")
    created = make_finding(active=True, severity="High")                       # WF1
    assert count_findings(staff, test_id, active="true") == open_before + 1
    stored = read_finding(staff, created["id"])
    assert stored["numerical_severity"] == "S1" and stored["sla_expiration_date"] is not None   # BR5 on create

    resp = staff.post(f"/api/v2/findings/{created['id']}/close/", {"note": "fixed in build 42"})   # WF2
    assert resp.status_code == 200
    assert count_findings(staff, test_id, active="true") == open_before
    closed = read_finding(staff, created["id"])
    assert closed["active"] is False and closed["is_mitigated"] is True and closed["mitigated"] is not None


@pytest.mark.cross
def test_wf2_rejection_leaves_wf1_record_and_count_intact(staff, seed, make_finding):
    test_id = seed["products"]["ra_off"]["test"]
    created = make_finding(product="ra_off", active=True)
    open_before = count_findings(staff, test_id, active="true")
    resp = staff.patch(f"/api/v2/findings/{created['id']}/", {"risk_accepted": True, "active": False})
    assert resp.status_code == 400                                              # BR3: product has simple RA off
    assert count_findings(staff, test_id, active="true") == open_before
    assert read_finding(staff, created["id"])["risk_accepted"] is False


@pytest.mark.cross
def test_reopen_after_close_counts_again(staff, seed, make_finding):
    test_id = seed["products"]["ra_on"]["test"]
    f = make_finding(active=True)
    staff.post(f"/api/v2/findings/{f['id']}/close/", {})
    open_mid = count_findings(staff, test_id, active="true")
    resp = staff.patch(f"/api/v2/findings/{f['id']}/", {"active": True, "is_mitigated": False, "mitigated": None})
    assert resp.status_code == 200
    assert count_findings(staff, test_id, active="true") == open_mid + 1


@pytest.mark.cross
def test_member_sees_staff_created_finding_in_shared_product(member, staff, make_finding):
    f = make_finding(client=staff)
    assert member.get(f"/api/v2/findings/{f['id']}/").status_code == 200


# ------------------------------------------------------------------ repeated requests
@pytest.mark.repeat
def test_repeated_identical_patch_is_idempotent(staff, make_finding):
    f = make_finding(active=True)
    first = staff.patch(f"/api/v2/findings/{f['id']}/", {"verified": True})
    second = staff.patch(f"/api/v2/findings/{f['id']}/", {"verified": True})
    assert first.status_code == second.status_code == 200
    a, b = first.json(), second.json()
    for key in ("active", "verified", "risk_accepted", "is_mitigated", "severity", "title"):
        assert a[key] == b[key]


@pytest.mark.repeat
def test_repeated_close_keeps_state_and_creates_no_duplicate_note(staff, make_finding):
    f = make_finding(active=True)
    body = {"note": "closing reason SQE-REPEAT"}
    r1 = staff.post(f"/api/v2/findings/{f['id']}/close/", body)
    after_first = read_finding(staff, f["id"])
    r2 = staff.post(f"/api/v2/findings/{f['id']}/close/", body)
    after_second = read_finding(staff, f["id"])
    assert r1.status_code == 200 and r2.status_code in (200, 400, 409)
    assert after_second["active"] is False and after_second["is_mitigated"] is True
    # specified: a retried close must not rewrite the closure date or duplicate the note
    assert after_second["mitigated"] == after_first["mitigated"], "repeated close rewrote the mitigation date"
    notes = [n for n in after_second.get("notes", []) if "SQE-REPEAT" in str(n.get("entry", n))]
    assert len(notes) <= 1, f"repeated close created {len(notes)} identical notes"


@pytest.mark.repeat
def test_repeated_create_does_not_create_duplicate_active_findings(staff, seed):
    test_id = seed["products"]["ra_on"]["test"]
    title = unique_title("REPEAT")
    body = {"test": test_id, "title": title, "severity": "Low", "numerical_severity": "S3",
            "description": "retry after network timeout", "active": True, "verified": False,
            "found_by": [seed["test_type_id"]]}
    before = count_findings(staff, test_id, active="true")
    first = staff.post("/api/v2/findings/", body)
    assert first.status_code == 201
    retry = staff.post("/api/v2/findings/", body)
    assert retry.status_code in (200, 201)
    assert retry.json()["id"] == first.json()["id"]

    # specified (test basis A4): a retried create must not leave two ACTIVE findings
    assert count_findings(staff, test_id, active="true") == before + 1, \
        "identical POST created a second active finding (no idempotency / dedup)"


@pytest.mark.repeat
def test_distinct_create_payload_is_not_replayed(staff, seed):
    test_id = seed["products"]["ra_on"]["test"]
    body = {"test": test_id, "title": unique_title("DISTINCT"), "severity": "Low",
            "description": "first description", "active": True, "verified": False,
            "found_by": [seed["test_type_id"]]}
    before = count_findings(staff, test_id, active="true")
    first = staff.post("/api/v2/findings/", body)
    second = staff.post("/api/v2/findings/", {**body, "description": "different description"})
    assert first.status_code == second.status_code == 201
    assert first.json()["id"] != second.json()["id"]
    assert count_findings(staff, test_id, active="true") == before + 2
