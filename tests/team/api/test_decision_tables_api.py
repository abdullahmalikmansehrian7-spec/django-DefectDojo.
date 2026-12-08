"""
Decision-table testing of BR2 (status invariants) and BR3 (simple risk acceptance gate)
through the live API.

POST /api/v2/findings/ - full table: conditions A(active) V(verified) D(duplicate)
F(false_p) R(risk_accepted) x product S(simple RA on/off) = 2**6 = 64 rules.
PATCH /api/v2/findings/{id}/ - one rule per outcome plus the MC/DC rows, starting from
a fresh finding whose state supplies the PATCH defaults (W = was risk accepted).

Every rejection is followed by a read-back proving the shared record did not change.
"""
from __future__ import annotations

import itertools

import pytest

from api_helpers import count_findings, read_finding, unique_title

MSG = {
    "D1": "Duplicate findings cannot be verified or active",
    "D2": "False positive findings cannot be verified.",
    "D3": "Simple risk acceptance is disabled for this product",
    "D4": "Active findings cannot be risk accepted.",
}


def expected(A, V, D, F, R, S, W=False):
    if (A or V) and D:
        return "D1"
    if F and V:
        return "D2"
    if R and not W and not S:
        return "D3"
    if A and R:
        return "D4"
    return "OK"


CREATE_RULES = list(itertools.product((False, True), repeat=6))


def rule_id(bits):
    return "".join(n if b else n.lower() for n, b in zip("AVDFRS", bits))


@pytest.mark.br2
@pytest.mark.br3
@pytest.mark.parametrize("bits", CREATE_RULES, ids=[rule_id(b) for b in CREATE_RULES])
def test_create_decision_table(bits, staff, seed, generated):
    A, V, D, F, R, S = bits
    product = "ra_on" if S else "ra_off"
    test_id = seed["products"][product]["test"]
    body = {
        "test": test_id, "title": unique_title("DT"), "severity": "Medium", "numerical_severity": "S2",
        "description": "decision table", "found_by": [seed["test_type_id"]],
        "active": A, "verified": V, "duplicate": D, "false_p": F, "risk_accepted": R,
    }
    before = count_findings(staff, test_id)
    resp = staff.post("/api/v2/findings/", body)
    outcome = expected(A, V, D, F, R, S)
    if outcome == "OK":
        assert resp.status_code == 201, resp.text[:300]
        stored = read_finding(staff, resp.json()["id"])
        # Source-backed normalization: update_finding_status treats explicit
        # activation as dominant over false-positive status on creation.
        # Keep checking the persisted state, including the normalization.
        expected_false_positive = F and not A
        assert (stored["active"], stored["verified"], stored["duplicate"], stored["false_p"], stored["risk_accepted"]) == \
               (A, V, D, expected_false_positive, R)
    else:
        assert resp.status_code == 400, f"{rule_id(bits)} expected {outcome}: {resp.status_code} {resp.text[:200]}"
        assert MSG[outcome] in resp.text
        assert count_findings(staff, test_id) == before


# (id, product, initial state of the finding, PATCH body, expected outcome)
PATCH_RULES = [
    ("D1-active+dup", "ra_on", {"active": True}, {"duplicate": True}, "D1"),
    ("D1-verified+dup", "ra_on", {"active": False, "verified": True}, {"duplicate": True}, "D1"),
    ("D1-off-dup-ok", "ra_on", {"active": False, "verified": False}, {"duplicate": True}, "OK"),
    ("D2-fp+verified", "ra_on", {"active": False, "verified": True}, {"false_p": True}, "D2"),
    ("D2-fp-unverified-ok", "ra_on", {"active": False, "verified": False}, {"false_p": True}, "OK"),
    ("D3-ra-off", "ra_off", {"active": False}, {"risk_accepted": True}, "D3"),
    ("D3-ra-on-ok", "ra_on", {"active": False}, {"risk_accepted": True}, "OK"),
    ("D4-active+ra", "ra_on", {"active": True}, {"risk_accepted": True}, "D4"),
    ("D4-deactivate+ra-ok", "ra_on", {"active": True}, {"risk_accepted": True, "active": False}, "OK"),
]


@pytest.mark.br2
@pytest.mark.br3
@pytest.mark.parametrize(("rid", "product", "initial", "patch", "outcome"), PATCH_RULES, ids=[r[0] for r in PATCH_RULES])
def test_patch_decision_table(rid, product, initial, patch, outcome, staff, make_finding):
    finding = make_finding(product=product, **initial)
    before = read_finding(staff, finding["id"])
    resp = staff.patch(f"/api/v2/findings/{finding['id']}/", patch)
    after = read_finding(staff, finding["id"])
    flags = ("active", "verified", "duplicate", "false_p", "risk_accepted")
    if outcome == "OK":
        assert resp.status_code == 200, resp.text[:300]
        for k, v in patch.items():
            assert after[k] == v
    else:
        assert resp.status_code == 400, f"{rid}: {resp.status_code} {resp.text[:200]}"
        assert MSG[outcome] in resp.text
        assert {k: after[k] for k in flags} == {k: before[k] for k in flags}
