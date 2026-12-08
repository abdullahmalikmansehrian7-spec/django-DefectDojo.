"""
Mitigated-metadata edit rule (part of WF2 "Triage a finding").

Rule (settings.EDITABLE_MITIGATED_DATA, dojo/finding/helper.py::can_edit_mitigated_data):
a request may set `mitigated` / `mitigated_by` only when the setting is enabled AND the
user is a superuser. Two Boolean conditions plus the "is a value being set" guard.
"""
from types import SimpleNamespace

import pytest
from django.test import override_settings
from rest_framework.exceptions import ValidationError

from dojo.finding.api.serializer import FindingCreateSerializer
from dojo.finding.helper import can_edit_mitigated_data
from dojo.finding.services import _validate_mitigated_editable
from team_doubles import make_product

SUPER = SimpleNamespace(is_superuser=True)
STAFF = SimpleNamespace(is_superuser=False)


@pytest.mark.parametrize(
    ("setting", "user", "expected"),
    [
        (True, SUPER, True),     # both conditions true
        (False, SUPER, False),   # MC/DC: setting flips the outcome
        (True, STAFF, False),    # MC/DC: superuser flag flips the outcome
        (True, None, False),     # no user at all (short-circuit on `user`)
    ],
    ids=["setting+super", "nosetting+super", "setting+staff", "setting+nouser"],
)
def test_can_edit_mitigated_data(setting, user, expected):
    with override_settings(EDITABLE_MITIGATED_DATA=setting):
        assert bool(can_edit_mitigated_data(user)) is expected


def test_no_mitigated_fields_is_always_allowed():
    with override_settings(EDITABLE_MITIGATED_DATA=False):
        _validate_mitigated_editable({"title": "x"}, STAFF)


def test_null_mitigated_values_are_ignored():
    with override_settings(EDITABLE_MITIGATED_DATA=False):
        _validate_mitigated_editable({"mitigated": None, "mitigated_by": None}, STAFF)


def test_allowed_editor_may_set_both():
    with override_settings(EDITABLE_MITIGATED_DATA=True):
        _validate_mitigated_editable({"mitigated": "2026-11-01T00:00:00Z", "mitigated_by": 3}, SUPER)


@pytest.mark.parametrize(
    ("data", "fields"),
    [
        ({"mitigated": "2026-11-01T00:00:00Z"}, {"mitigated"}),
        ({"mitigated_by": 3}, {"mitigated_by"}),
        ({"mitigated": "2026-11-01T00:00:00Z", "mitigated_by": 3}, {"mitigated", "mitigated_by"}),
        ({"mitigated": "2026-11-01T00:00:00Z", "mitigated_by": None}, {"mitigated"}),
    ],
    ids=["mitigated-only", "mitigated_by-only", "both", "mitigated+null-by"],
)
def test_disallowed_editor_gets_field_errors(data, fields):
    with override_settings(EDITABLE_MITIGATED_DATA=False), pytest.raises(ValidationError) as excinfo:
        _validate_mitigated_editable(data, STAFF)
    assert set(excinfo.value.detail) == fields
    for field in fields:
        assert "EDITABLE_MITIGATED_DATA=false" in str(excinfo.value.detail[field][0])


@pytest.mark.known_defect
@pytest.mark.xfail(strict=True, reason="DEF-03 open: remove this marker in the fix PR (fails before the fix, passes after)")
def test_def03_create_serializer_lets_allowed_superuser_set_mitigated():
    """
    DEF-03 (see docs/sqe/12_defects_and_rca.md). Specified behaviour: with
    EDITABLE_MITIGATED_DATA=True a superuser may create a finding with `mitigated` set.
    Source review: FindingCreateSerializer.validate reads the user with
    getattr(getattr(self.context, "request", None), "user", None); self.context is a dict,
    so the user is always None and the request is rejected.
    This test FAILS on the baseline and PASSES after the documented fix PR.
    """
    request = SimpleNamespace(method="POST", user=SUPER)
    serializer = FindingCreateSerializer(context={"request": request})
    test = SimpleNamespace(engagement=SimpleNamespace(product=make_product()))
    with override_settings(EDITABLE_MITIGATED_DATA=True):
        data = serializer.validate({"test": test, "active": False, "verified": False,
                                    "mitigated": "2026-11-01T00:00:00Z"})
    assert data["mitigated"] == "2026-11-01T00:00:00Z"
