"""
BR4 lifecycle: Active -> Mitigated / False Positive / Out of Scope / Duplicate through
dojo/finding/helper.py::close_finding (shared by the UI close form and
POST /api/v2/findings/{id}/close/).
"""
from datetime import date, datetime, timezone
from types import SimpleNamespace
from unittest import mock

import pytest

from dojo.finding import helper
from team_doubles import make_finding

F = "dojo.finding.helper."
USER = SimpleNamespace(id=7, pk=7, username="sqe_staff")


@pytest.fixture
def deps():
    with mock.patch(F + "_create_note_if_provided", return_value="NOTE") as note, \
            mock.patch(F + "ra_helper") as ra, \
            mock.patch(F + "locations_enabled", return_value=False) as locs, \
            mock.patch(F + "close_external_issue") as ext, \
            mock.patch(F + "_save_finding_with_jira_sync") as save, \
            mock.patch(F + "create_notification") as notify, \
            mock.patch(F + "reverse", return_value="/finding/42"):
        yield SimpleNamespace(note=note, ra=ra, locs=locs, ext=ext, save=save, notify=notify)


def close(f, **overrides):
    args = dict(finding=f, user=USER, is_mitigated=True, mitigated=None, mitigated_by=None,
                false_p=False, out_of_scope=False, duplicate=False, note_entry="fixed in 1.2", note_type=None)
    args.update(overrides)
    # Exercise the pure status logic with doubles; the transaction wrapper is
    # exercised by the database-backed recovery tests, not bypassed there.
    helper.close_finding.__wrapped__(**args)


@pytest.mark.br4
def test_close_active_finding_as_mitigated(deps):
    status = SimpleNamespace(save=mock.Mock())
    f = make_finding(active=True, under_review=True)
    f.status_finding.all.return_value = [status]
    close(f)
    assert f.active is False and f.is_mitigated is True
    assert isinstance(f.mitigated, datetime)
    assert f.mitigated_by is USER
    assert (f.false_p, f.out_of_scope, f.duplicate, f.under_review) == (False, False, False, False)
    assert f.review_requested_by is None
    assert f.last_reviewed_by is USER
    deps.ra.risk_unaccept.assert_called_once_with(USER, f, perform_save=False)
    assert status.mitigated is True and status.mitigated_by is USER
    deps.save.assert_called_once_with(f, new_note="NOTE")
    f.reviewers.clear.assert_called_once_with()
    assert deps.notify.call_args.kwargs["event"] == "finding_closed"


@pytest.mark.br4
@pytest.mark.parametrize("flag", ["false_p", "out_of_scope", "duplicate"])
def test_close_with_reason_flag(deps, flag):
    f = make_finding(active=True)
    f.status_finding.all.return_value = []
    close(f, **{flag: 1})                 # truthy non-bool is normalised to True
    assert getattr(f, flag) is True
    assert f.active is False


def test_close_uses_supplied_date_and_user(deps):
    f = make_finding()
    f.status_finding.all.return_value = []
    other = SimpleNamespace(id=9)
    close(f, mitigated=date(2026, 11, 20), mitigated_by=other)
    assert f.mitigated.date() == date(2026, 11, 20)
    assert f.mitigated.tzinfo is not None
    assert f.mitigated_by is other


def test_close_with_locations_feature(deps):
    deps.locs.return_value = True
    ref = mock.Mock()
    f = make_finding()
    f.locations.all.return_value = [ref]
    close(f)
    ref.set_status.assert_called_once()
    f.status_finding.all.assert_not_called()


@pytest.mark.parametrize(("value", "aware"), [
    (None, None),
    (datetime(2026, 11, 20, 10, 0), True),
    (datetime(2026, 11, 20, 10, 0, tzinfo=timezone.utc), True),
    (date(2026, 11, 20), True),
])
def test_normalize_datetime(value, aware):
    result = helper.normalize_datetime(value)
    if value is None:
        assert result is None
    else:
        assert result.tzinfo is not None
