"""
BR5 severity classification and SLA deadline (dojo/finding/models.py).

  severity      numerical  number   SLA days (seed SLA config)
  Critical      S0         4        7
  High          S1         3        30
  Medium        S2         2        90
  Low           S3         1        120
  Info          S4         0        no SLA (no attribute)
  anything else S5         5

The SLA deadline is sla_start_date (or date) + SLA days, only when that severity's
`enforce_<severity>` flag is on. BVA on SLA days: 0 (lower limit of the
SLA_Configuration validator), 1, and a period large enough to overflow `date`.
"""
from datetime import date, datetime, timezone
from types import SimpleNamespace
from unittest import mock

import pytest

from dojo.models import Finding

M = "dojo.finding.models."


@pytest.mark.br5
@pytest.mark.parametrize(("severity", "numerical", "number"), [
    ("Critical", "S0", 4), ("High", "S1", 3), ("Medium", "S2", 2), ("Low", "S3", 1), ("Info", "S4", 0),
    ("critical", "S5", 5), ("", "S5", 5), (None, "S5", 5),
])
def test_severity_mappings(severity, numerical, number):
    assert Finding.get_numerical_severity(severity) == numerical
    assert Finding.get_number_severity(severity) == number


@pytest.mark.br5
@pytest.mark.parametrize(("num", "severity"), [(-1, None), (0, "Info"), (1, "Low"), (2, "Medium"),
                                               (3, "High"), (4, "Critical"), (5, None)])
def test_get_severity_inverse_mapping_bva(num, severity):
    assert Finding.get_severity(num) == severity


def sla_config(days=30, enforce=True):
    return SimpleNamespace(critical=days, high=days, medium=days, low=days,
                           enforce_critical=enforce, enforce_high=enforce,
                           enforce_medium=enforce, enforce_low=enforce)


def finding(severity="High", **kw):
    f = Finding(title="t", severity=severity, date=kw.pop("date", date(2026, 11, 1)))
    for k, v in kw.items():
        setattr(f, k, v)
    return f


@pytest.fixture
def no_custom_sla_method():
    with mock.patch("dojo.utils.get_custom_method", return_value=None):
        yield


@pytest.mark.br5
@pytest.mark.parametrize(("days", "expected"), [
    (0, date(2026, 11, 1)),     # lower limit: due the same day
    (1, date(2026, 11, 2)),     # just above the lower limit
    (30, date(2026, 12, 1)),
])
def test_sla_expiration_date_bva(no_custom_sla_method, days, expected):
    f = finding()
    with mock.patch.object(Finding, "get_sla_configuration", return_value=sla_config(days)):
        f._set_sla_expiration_date()
    assert f.sla_expiration_date == expected


@pytest.mark.br5
def test_sla_not_enforced_clears_deadline(no_custom_sla_method):
    f = finding(sla_expiration_date=date(2027, 1, 1))
    with mock.patch.object(Finding, "get_sla_configuration", return_value=sla_config(30, enforce=False)):
        f._set_sla_expiration_date()
    assert f.sla_expiration_date is None


@pytest.mark.br5
def test_info_severity_has_no_sla_period(no_custom_sla_method):
    f = finding(severity="Info")
    with mock.patch.object(Finding, "get_sla_configuration", return_value=sla_config(30)):
        assert f.get_sla_period() == (None, None)
        f._set_sla_expiration_date()
    assert f.sla_expiration_date is None


@pytest.mark.br5
def test_custom_sla_method_takes_precedence():
    f = finding()
    custom = mock.Mock(return_value=(5, True))
    with mock.patch("dojo.utils.get_custom_method", return_value=custom):
        assert f.get_sla_period() == (5, True)
    custom.assert_called_once_with(f)


@pytest.mark.br5
def test_sla_start_date_string_is_parsed_and_preferred(no_custom_sla_method):
    f = finding(sla_start_date="2026-11-10")
    with mock.patch.object(Finding, "get_sla_configuration", return_value=sla_config(7)):
        f._set_sla_expiration_date()
    assert f.sla_expiration_date == date(2026, 11, 17)


@pytest.mark.br5
@pytest.mark.parametrize(("days", "expected"), [(10**8, date.max), (-(10**8), date.min)],
                         ids=["overflow-high", "overflow-low"])
def test_sla_overflow_is_clamped(no_custom_sla_method, days, expected):
    f = finding()
    with mock.patch.object(Finding, "get_sla_configuration", return_value=sla_config(days)):
        f._set_sla_expiration_date()
    assert f.sla_expiration_date == expected


@pytest.mark.parametrize("enabled", [True, False])
def test_set_sla_expiration_respects_global_switch(enabled):
    f = finding()
    with mock.patch("dojo.models.System_Settings.objects") as objects, \
            mock.patch.object(Finding, "_set_sla_expiration_date") as internal:
        objects.get.return_value = SimpleNamespace(enable_finding_sla=enabled)
        f.set_sla_expiration_date()
    assert internal.called is enabled


@pytest.mark.br5
@pytest.mark.parametrize(("expiry", "mitigated", "today", "expected"), [
    (None, None, date(2026, 11, 5), None),
    (date(2026, 11, 10), None, date(2026, 11, 9), 1),      # just before the deadline
    (date(2026, 11, 10), None, date(2026, 11, 10), 0),     # on the deadline
    (date(2026, 11, 10), None, date(2026, 11, 11), -1),    # just after: breached
    (date(2026, 11, 10), date(2026, 11, 8), date(2026, 12, 1), 2),
    (date(2026, 11, 10), datetime(2026, 11, 12, 9, 0), date(2026, 12, 1), -2),
])
def test_sla_days_remaining_bva(expiry, mitigated, today, expected):
    f = finding(sla_expiration_date=expiry, mitigated=mitigated)
    with mock.patch(M + "get_current_date", return_value=today):
        assert f.sla_days_remaining() == expected
    assert f.sla_deadline() == expiry


@pytest.mark.parametrize(("start", "mitigated", "today", "expected"), [
    (date(2026, 11, 1), None, date(2026, 11, 11), 10),
    ("2026-11-01", None, date(2026, 11, 2), 1),
    (datetime(2026, 11, 1, 12, 0, tzinfo=timezone.utc), None, date(2026, 11, 3), 2),
    (date(2026, 11, 1), datetime(2026, 11, 4, 8, 0), date(2026, 12, 1), 3),
    (date(2026, 11, 1), date(2026, 11, 6), date(2026, 12, 1), 5),
    (date(2026, 11, 5), None, date(2026, 11, 1), 0),      # future start date never gives negative age
])
def test_age_calculation(start, mitigated, today, expected):
    f = finding(mitigated=mitigated)
    with mock.patch(M + "get_current_date", return_value=today):
        assert f._age(start) == expected


def test_age_and_sla_age_properties():
    f = finding(date=date(2026, 11, 1), sla_start_date=date(2026, 11, 5))
    with mock.patch(M + "get_current_date", return_value=date(2026, 11, 11)):
        assert f.age == 10
        assert f.sla_age == 6
    f.sla_start_date = None
    assert f.get_sla_start_date() == date(2026, 11, 1)


def test_sla_configuration_comes_from_product():
    f = finding()
    product = SimpleNamespace(sla_configuration="cfg")
    with mock.patch.object(Finding, "test", new=SimpleNamespace(engagement=SimpleNamespace(product=product))):
        assert f.get_sla_configuration() == "cfg"


# ---------------------------------------------------------------- status label (BR4 states)
@pytest.mark.br4
@pytest.mark.parametrize(("flags", "label"), [
    ({}, "Inactive"),
    ({"active": True}, "Active"),
    ({"active": True, "verified": True}, "Active, Verified"),
    ({"under_review": True}, "Under Review, Inactive"),
    ({"is_mitigated": True}, "Inactive, Mitigated"),
    ({"mitigated": datetime(2026, 11, 1)}, "Inactive, Mitigated"),
    ({"false_p": True}, "Inactive, False Positive"),
    ({"out_of_scope": True}, "Inactive, Out Of Scope"),
    ({"duplicate": True}, "Inactive, Duplicate"),
    ({"risk_accepted": True}, "Inactive, Risk Accepted"),
])
def test_status_labels(flags, label):
    f = finding(active=False)
    for k, v in flags.items():
        setattr(f, k, v)
    assert f.status() == label
