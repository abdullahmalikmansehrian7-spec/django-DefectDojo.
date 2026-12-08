"""
MC/DC independence pairs derived from the MCC table (docs/sqe/07_whitebox_static_mutation.md).

Each pair flips exactly one condition, keeps every other input fixed, and the outcome
of the decision under test flips with it - showing that condition independently affects
the decision. The same pairs are run against all three implementations of the rule so
that a divergence between the API v2 serializers and the extracted service is caught:

  * dojo.finding.services._validate_status_invariants      (extracted service, API v3)
  * dojo.finding.api.serializer.FindingSerializer.validate        (live: PATCH/PUT /api/v2/findings/{id}/)
  * dojo.finding.api.serializer.FindingCreateSerializer.validate  (live: POST /api/v2/findings/)
"""
from types import SimpleNamespace
from unittest import mock

import pytest
from rest_framework.exceptions import ValidationError

from dojo.finding.api.serializer import FindingCreateSerializer, FindingSerializer
from dojo.finding.services import _validate_status_invariants
from team_doubles import make_finding, make_product
from dojo.models import Endpoint


@pytest.fixture(autouse=True)
def isolate_serializer_authorization_queries():
    # These unit tests exercise status and severity rules, not endpoint permissions.
    # Actual authorization is covered separately by browser and API integration tests.
    with mock.patch('dojo.finding.api.serializer.locations_enabled', return_value=False), \
            mock.patch('dojo.finding.api.serializer.get_authorized_endpoints', return_value=Endpoint.objects.none()):
        yield


BASE = {"A": False, "V": False, "D": False, "F": False, "R": False, "W": False, "S": False}

# (pair id, flipped condition, inputs giving TRUE outcome, expected rule) - the FALSE row is
# the same inputs with the flipped condition negated, and must return OK.
PAIRS = [
    ("MCDC-D1-A", "A", {"A": True, "D": True}, "D1"),
    ("MCDC-D1-V", "V", {"V": True, "D": True}, "D1"),
    ("MCDC-D1-D", "D", {"A": True, "D": True}, "D1"),
    ("MCDC-D2-F", "F", {"F": True, "V": True}, "D2"),
    ("MCDC-D2-V", "V", {"F": True, "V": True}, "D2"),
    ("MCDC-D3-R", "R", {"R": True}, "D3"),
    ("MCDC-D3-W", "W", {"R": True}, "D3"),
    ("MCDC-D3-S", "S", {"R": True}, "D3"),
    ("MCDC-D4-A", "A", {"A": True, "R": True, "W": True}, "D4"),
    ("MCDC-D4-R", "R", {"A": True, "R": True, "W": True}, "D4"),
]

MESSAGES = {
    "D1": "Duplicate findings cannot be verified or active",
    "D2": "False positive findings cannot be verified.",
    "D3": "Simple risk acceptance is disabled for this product, use the UI to accept this finding.",
    "D4": "Active findings cannot be risk accepted.",
}


def _rows(true_inputs, flipped):
    true_row = {**BASE, **true_inputs}
    false_row = {**true_row, flipped: not true_row[flipped]}
    return true_row, false_row


def run_service(row):
    _validate_status_invariants(
        is_active=row["A"], is_verified=row["V"], is_duplicate=row["D"], is_false_p=row["F"],
        is_risk_accepted=row["R"], was_risk_accepted=row["W"], product=make_product(simple_ra=row["S"]),
    )


def run_update_serializer(row):
    instance = make_finding(risk_accepted=row["W"], simple_ra=row["S"])
    request = SimpleNamespace(method="PATCH", user=SimpleNamespace(is_authenticated=True, is_staff=True, is_superuser=False))
    serializer = FindingSerializer(instance=instance, context={"request": request})
    data = {"active": row["A"], "verified": row["V"], "duplicate": row["D"],
            "false_p": row["F"], "risk_accepted": row["R"]}
    with mock.patch.object(FindingSerializer, "process_risk_acceptance"):
        serializer.validate(data)


IMPLEMENTATIONS = {"service": run_service, "v2-update": run_update_serializer}


def _assert_outcome(runner, row, expected):
    if expected == "OK":
        runner(row)
        return
    with pytest.raises(ValidationError) as excinfo:
        runner(row)
    assert str(excinfo.value.detail[0]) == MESSAGES[expected]


@pytest.mark.mcdc
@pytest.mark.parametrize("impl", IMPLEMENTATIONS)
@pytest.mark.parametrize(("pair_id", "flipped", "true_inputs", "rule"), PAIRS, ids=[p[0] for p in PAIRS])
def test_mcdc_pair(impl, pair_id, flipped, true_inputs, rule):
    runner = IMPLEMENTATIONS[impl]
    true_row, false_row = _rows(true_inputs, flipped)
    _assert_outcome(runner, true_row, rule)
    _assert_outcome(runner, false_row, "OK")


# --- FindingCreateSerializer: a new finding cannot already be risk accepted (W is fixed
# False), so the W pair does not apply and D4 needs S=True to get past D3. -------------------
CREATE_PAIRS = [p for p in PAIRS if p[0] != "MCDC-D3-W"]


def run_create_serializer(row):
    test = SimpleNamespace(engagement=SimpleNamespace(product=make_product(simple_ra=row["S"])))
    request = SimpleNamespace(method="POST", user=SimpleNamespace(is_authenticated=True, is_staff=True, is_superuser=False))
    serializer = FindingCreateSerializer(context={"request": request})
    data = {"test": test, "active": row["A"], "verified": row["V"], "duplicate": row["D"],
            "false_p": row["F"], "risk_accepted": row["R"]}
    serializer.validate(data)


@pytest.mark.mcdc
@pytest.mark.parametrize(("pair_id", "flipped", "true_inputs", "rule"), CREATE_PAIRS, ids=[p[0] for p in CREATE_PAIRS])
def test_mcdc_pair_create_serializer(pair_id, flipped, true_inputs, rule):
    true_inputs = dict(true_inputs)
    if rule == "D4":
        true_inputs.pop("W", None)
        true_inputs["S"] = True
    true_row, false_row = _rows(true_inputs, flipped)
    _assert_outcome(run_create_serializer, true_row, rule)
    _assert_outcome(run_create_serializer, false_row, "OK")


def test_create_serializer_defaults_reporter_to_request_user():
    request = SimpleNamespace(method="POST", user=SimpleNamespace(is_authenticated=True, is_staff=True, is_superuser=False, username="sqe_member"))
    serializer = FindingCreateSerializer(context={"request": request})
    test = SimpleNamespace(engagement=SimpleNamespace(product=make_product()))
    data = serializer.validate({"test": test, "active": True, "verified": False})
    assert data["reporter"] is request.user


def test_create_serializer_keeps_explicit_reporter():
    request = SimpleNamespace(method="POST", user=SimpleNamespace(is_authenticated=True, is_staff=True, is_superuser=False))
    other = SimpleNamespace(username="someone")
    serializer = FindingCreateSerializer(context={"request": request})
    test = SimpleNamespace(engagement=SimpleNamespace(product=make_product()))
    data = serializer.validate({"test": test, "active": True, "verified": False, "reporter": other})
    assert data["reporter"] is other


def test_update_serializer_put_uses_creation_defaults_not_instance():
    """PUT (non-PATCH): absent flags default to active=True, others False - not to the instance."""
    instance = make_finding(active=False, verified=True, duplicate=False, simple_ra=True)
    request = SimpleNamespace(method="PUT", user=SimpleNamespace(is_authenticated=True, is_staff=True, is_superuser=False))
    serializer = FindingSerializer(instance=instance, context={"request": request})
    with mock.patch.object(FindingSerializer, "process_risk_acceptance"):
        # duplicate=True with defaulted active=True must hit D1 even though instance.active is False
        with pytest.raises(ValidationError) as excinfo:
            serializer.validate({"duplicate": True})
    assert str(excinfo.value.detail[0]) == MESSAGES["D1"]
