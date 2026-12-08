"""
BR4 state-transition testing of the finding lifecycle through the API.

States (docs/sqe/01_scope_and_test_basis.md, from finding_status_definitions.md):
  ACTIVE       active, not verified
  VERIFIED     active + verified
  MITIGATED    closed: inactive, is_mitigated
  FALSE_POS    inactive + false_p
  OUT_OF_SCOPE inactive + out_of_scope
  DUPLICATE    inactive + duplicate
  RISK_ACC     inactive + risk_accepted        (product with simple risk acceptance)

Every allowed transition is executed once, and at least one disallowed transition from
every state is attempted; after a rejection the read-back must show the old state.
"""
from __future__ import annotations

import pytest

from api_helpers import read_finding

FLAGS = ("active", "verified", "is_mitigated", "false_p", "out_of_scope", "duplicate", "risk_accepted")


def state_of(f):
    if f["risk_accepted"]:
        return "RISK_ACC"
    if f["false_p"]:
        return "FALSE_POS"
    if f["out_of_scope"]:
        return "OUT_OF_SCOPE"
    if f["duplicate"]:
        return "DUPLICATE"
    if f["is_mitigated"] and not f["active"]:
        return "MITIGATED"
    if f["active"] and f["verified"]:
        return "VERIFIED"
    if f["active"]:
        return "ACTIVE"
    return "INACTIVE"


def enter(state, staff, make_finding):
    """Create a finding and drive it into `state` using allowed transitions only."""
    f = make_finding(active=True, verified=False)
    fid = f["id"]
    steps = {
        "ACTIVE": [],
        "VERIFIED": [("patch", {"verified": True})],
        "MITIGATED": [("close", {})],
        "FALSE_POS": [("close", {"false_p": True})],
        "OUT_OF_SCOPE": [("close", {"out_of_scope": True})],
        "DUPLICATE": [("close", {"duplicate": True})],
        "RISK_ACC": [("patch", {"risk_accepted": True, "active": False})],
    }[state]
    for kind, body in steps:
        url = f"/api/v2/findings/{fid}/" + ("close/" if kind == "close" else "")
        resp = staff.post(url, body, record=False) if kind == "close" else staff.patch(url, body, record=False)
        assert resp.status_code == 200, f"could not enter {state}: {resp.status_code} {resp.text[:200]}"
    current = read_finding(staff, fid)
    assert state_of(current) == state
    return current


# (from, action, body, to)
ALLOWED = [
    ("ACTIVE", "patch", {"verified": True}, "VERIFIED"),
    ("ACTIVE", "close", {}, "MITIGATED"),
    ("ACTIVE", "close", {"false_p": True}, "FALSE_POS"),
    ("ACTIVE", "close", {"out_of_scope": True}, "OUT_OF_SCOPE"),
    ("ACTIVE", "close", {"duplicate": True}, "DUPLICATE"),
    ("ACTIVE", "patch", {"risk_accepted": True, "active": False}, "RISK_ACC"),
    ("VERIFIED", "close", {}, "MITIGATED"),
    ("VERIFIED", "patch", {"verified": False}, "ACTIVE"),
    ("MITIGATED", "patch", {"active": True, "is_mitigated": False, "mitigated": None}, "ACTIVE"),   # reopen
    ("FALSE_POS", "patch", {"false_p": False, "active": True, "is_mitigated": False, "mitigated": None}, "ACTIVE"),
    ("OUT_OF_SCOPE", "patch", {"out_of_scope": False, "active": True, "is_mitigated": False, "mitigated": None}, "ACTIVE"),
    ("DUPLICATE", "patch", {"duplicate": False, "active": True, "is_mitigated": False, "mitigated": None}, "ACTIVE"),
    ("RISK_ACC", "patch", {"risk_accepted": False}, "ACTIVE"),       # unaccept re-activates (not mitigated)
]

# (from, body, rule that must reject it)
DISALLOWED = [
    ("ACTIVE", {"risk_accepted": True}, "Active findings cannot be risk accepted."),
    ("ACTIVE", {"duplicate": True}, "Duplicate findings cannot be verified or active"),
    ("VERIFIED", {"false_p": True}, "False positive findings cannot be verified."),
    ("MITIGATED", {"duplicate": True, "active": True}, "Duplicate findings cannot be verified or active"),
    ("FALSE_POS", {"verified": True}, "False positive findings cannot be verified."),
    ("OUT_OF_SCOPE", {"active": True, "risk_accepted": True}, "Active findings cannot be risk accepted."),
    ("DUPLICATE", {"active": True}, "Duplicate findings cannot be verified or active"),
    ("RISK_ACC", {"active": True}, "Active findings cannot be risk accepted."),
]


@pytest.mark.br4
@pytest.mark.parametrize(("src", "action", "body", "dst"), ALLOWED,
                         ids=[f"{a}-to-{d}-{i}" for i, (a, _, _, d) in enumerate(ALLOWED)])
def test_allowed_transition(src, action, body, dst, staff, make_finding):
    f = enter(src, staff, make_finding)
    url = f"/api/v2/findings/{f['id']}/" + ("close/" if action == "close" else "")
    resp = staff.post(url, body) if action == "close" else staff.patch(url, body)
    assert resp.status_code == 200, resp.text[:300]
    assert state_of(read_finding(staff, f["id"])) == dst


@pytest.mark.br4
@pytest.mark.parametrize(("src", "body", "message"), DISALLOWED,
                         ids=[f"{s}-{i}" for i, (s, _, _) in enumerate(DISALLOWED)])
def test_disallowed_transition_is_rejected_and_state_kept(src, body, message, staff, make_finding):
    f = enter(src, staff, make_finding)
    resp = staff.patch(f"/api/v2/findings/{f['id']}/", body)
    assert resp.status_code == 400, f"{src} + {body}: {resp.status_code} {resp.text[:200]}"
    assert message in resp.text
    after = read_finding(staff, f["id"])
    assert {k: after[k] for k in FLAGS} == {k: f[k] for k in FLAGS}
    assert state_of(after) == src


def test_every_state_has_a_disallowed_transition():
    states = {s for s, _, _, _ in ALLOWED} | {d for _, _, _, d in ALLOWED}
    assert states == {s for s, _, _ in DISALLOWED}
