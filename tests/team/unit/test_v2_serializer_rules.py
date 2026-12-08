"""
Remaining branches of the live API v2 rule code used by WF1/WF2
(dojo/finding/api/serializer.py): validate_severity, the mitigated-edit gate inside
validate(), and FindingSerializer.process_risk_acceptance.
"""
from types import SimpleNamespace
from unittest import mock

import pytest
from django.test import override_settings
from rest_framework import serializers

from dojo.finding.api.serializer import FindingCreateSerializer, FindingSerializer
from team_doubles import make_finding, make_product
from dojo.models import Endpoint


@pytest.fixture(autouse=True)
def isolate_serializer_authorization_queries():
    # These unit tests exercise status and severity rules, not endpoint permissions.
    # Actual authorization is covered separately by browser and API integration tests.
    with mock.patch('dojo.finding.api.serializer.locations_enabled', return_value=False), \
            mock.patch('dojo.finding.api.serializer.get_authorized_endpoints', return_value=Endpoint.objects.none()):
        yield


STAFF = SimpleNamespace(is_authenticated=True, is_staff=True, is_superuser=False)


@pytest.mark.br5
@pytest.mark.parametrize("cls", [FindingSerializer, FindingCreateSerializer])
def test_validate_severity(cls):
    serializer = cls(context={"request": SimpleNamespace(method="POST", user=STAFF)})
    assert serializer.validate_severity("High") == "High"
    with pytest.raises(serializers.ValidationError):
        serializer.validate_severity("high")


@pytest.mark.parametrize(("data", "fields"), [
    ({"mitigated": "2026-11-01T00:00:00Z"}, {"mitigated"}),
    ({"mitigated_by": 3}, {"mitigated_by"}),
    ({"mitigated": "2026-11-01T00:00:00Z", "mitigated_by": 3}, {"mitigated", "mitigated_by"}),
])
def test_update_serializer_blocks_mitigated_edit_for_staff(data, fields):
    serializer = FindingSerializer(instance=make_finding(),
                                   context={"request": SimpleNamespace(method="PATCH", user=STAFF)})
    with override_settings(EDITABLE_MITIGATED_DATA=False), pytest.raises(serializers.ValidationError) as excinfo:
        serializer.validate(dict(data))
    assert set(excinfo.value.detail) == fields


def test_update_serializer_allows_mitigated_edit_for_superuser():
    serializer = FindingSerializer(instance=make_finding(active=False),
                                   context={"request": SimpleNamespace(method="PATCH",
                                                                       user=SimpleNamespace(is_authenticated=True, is_staff=True, is_superuser=True))})
    with override_settings(EDITABLE_MITIGATED_DATA=True), \
            mock.patch.object(FindingSerializer, "process_risk_acceptance"):
        data = serializer.validate({"mitigated": "2026-11-01T00:00:00Z"})
    assert data["mitigated"] == "2026-11-01T00:00:00Z"


@pytest.mark.parametrize(("data", "fields"), [
    ({"mitigated": "2026-11-01T00:00:00Z"}, {"mitigated"}),
    ({"mitigated_by": 3}, {"mitigated_by"}),
    ({"mitigated": "2026-11-01T00:00:00Z", "mitigated_by": 3}, {"mitigated", "mitigated_by"}),
])
def test_create_serializer_blocks_mitigated_edit(data, fields):
    serializer = FindingCreateSerializer(context={"request": SimpleNamespace(method="POST", user=STAFF)})
    test = SimpleNamespace(engagement=SimpleNamespace(product=make_product()))
    with override_settings(EDITABLE_MITIGATED_DATA=False), pytest.raises(serializers.ValidationError) as excinfo:
        serializer.validate({"test": test, "active": False, "verified": False, **data})
    assert set(excinfo.value.detail) == fields


# ---------------------------------------------------------------- process_risk_acceptance (v2)
def _serializer(instance):
    return FindingSerializer(instance=instance, context={"request": SimpleNamespace(method="PATCH", user=STAFF)})


@pytest.mark.br3
@pytest.mark.parametrize(("data", "kwargs", "accept", "unaccept"), [
    ({"risk_accepted": True}, {"active": False, "simple_ra": True}, True, False),
    ({"risk_accepted": True, "active": True}, {"active": False, "simple_ra": True}, False, False),
    ({"risk_accepted": True}, {"active": False, "simple_ra": False}, False, False),
    ({"risk_accepted": True}, {"risk_accepted": True, "simple_ra": True}, False, False),
    ({"risk_accepted": False}, {"risk_accepted": True}, False, True),
    ({"risk_accepted": False}, {"risk_accepted": False}, False, False),
    ({"risk_accepted": None}, {"risk_accepted": True}, False, False),
    ({}, {}, False, False),
], ids=["accept", "active-in-request", "product-disabled", "already-accepted",
        "unaccept", "unaccept-noop", "null-noop", "absent-noop"])
def test_v2_process_risk_acceptance(data, kwargs, accept, unaccept):
    finding = make_finding(**kwargs)
    with mock.patch("dojo.risk_acceptance.helper.simple_risk_accept") as acc, \
            mock.patch("dojo.risk_acceptance.helper.risk_unaccept") as unacc:
        _serializer(finding).process_risk_acceptance(data)
    assert acc.called is accept
    assert unacc.called is unaccept
