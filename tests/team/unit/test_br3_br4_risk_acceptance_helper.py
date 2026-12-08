"""
BR3/BR4 state changes performed by dojo/risk_acceptance/helper.py:

  simple_risk_accept: allowed only when product.enable_simple_risk_acceptance;
                      Active -> Risk Accepted (active=False, risk_accepted=True)
  risk_unaccept:      Risk Accepted -> Active, but the finding is re-activated only when
                      NOT mitigated AND NOT false_p AND NOT out_of_scope (3-condition decision)
"""
from types import SimpleNamespace
from unittest import mock

import pytest
from django.core.exceptions import PermissionDenied

from dojo.risk_acceptance import helper
from team_doubles import make_finding

H = "dojo.risk_acceptance.helper."
USER = SimpleNamespace(id=7, pk=7, username="sqe_staff")


@pytest.fixture
def side_effects():
    with mock.patch(H + "jira_services") as jira, \
            mock.patch(H + "post_jira_comment") as comment, \
            mock.patch(H + "Notes") as notes, \
            mock.patch(H + "Dojo_User") as dojo_user, \
            mock.patch(H + "update_endpoint_statuses") as endpoints, \
            mock.patch(H + "remove_from_any_risk_acceptance") as remove:
        jira.is_push_all_issues.return_value = False
        jira.is_keep_in_sync.return_value = False
        dojo_user.generate_full_name.return_value = "Staff SQE"
        yield SimpleNamespace(jira=jira, comment=comment, notes=notes, endpoints=endpoints, remove=remove)


@pytest.mark.br3
def test_simple_risk_accept_denied_when_product_disabled(side_effects):
    f = make_finding(active=True, simple_ra=False)
    with pytest.raises(PermissionDenied):
        helper.simple_risk_accept(USER, f)
    assert f.active is True and f.risk_accepted is False
    f.save.assert_not_called()


@pytest.mark.br3
@pytest.mark.br4
def test_simple_risk_accept_transitions_active_to_accepted(side_effects):
    f = make_finding(active=True, simple_ra=True)
    helper.simple_risk_accept(USER, f)
    assert f.risk_accepted is True
    assert f.active is False
    side_effects.endpoints.assert_called_once_with(f, accept_risk=True)
    f.save.assert_called_once_with(dedupe_option=False)
    side_effects.jira.push.assert_not_called()
    assert "has risk accepted this finding" in side_effects.notes.objects.create.call_args.kwargs["entry"]


@pytest.mark.parametrize(("push_all", "keep_sync"), [(True, False), (False, True)])
def test_simple_risk_accept_pushes_to_jira_when_configured(side_effects, push_all, keep_sync):
    side_effects.jira.is_push_all_issues.return_value = push_all
    side_effects.jira.is_keep_in_sync.return_value = keep_sync
    f = make_finding(simple_ra=True)
    helper.simple_risk_accept(None, f, perform_save=False)
    side_effects.jira.push.assert_called_once_with(f)
    f.save.assert_not_called()
    side_effects.notes.objects.create.assert_not_called()     # no user -> no note


@pytest.mark.br4
def test_risk_unaccept_is_no_op_when_not_accepted(side_effects):
    f = make_finding(active=False, risk_accepted=False)
    helper.risk_unaccept(USER, f)
    assert f.active is False
    side_effects.remove.assert_not_called()
    f.save.assert_not_called()


@pytest.mark.br4
@pytest.mark.parametrize(("mitigated", "false_p", "out_of_scope", "reactivated"), [
    (None, False, False, True),         # all three conditions true -> re-activate
    ("2026-11-01", False, False, False),  # MC/DC: mitigated flips the outcome
    (None, True, False, False),         # MC/DC: false_p flips the outcome
    (None, False, True, False),         # MC/DC: out_of_scope flips the outcome
], ids=["open", "mitigated", "false_p", "out_of_scope"])
def test_risk_unaccept_reactivation_decision(side_effects, mitigated, false_p, out_of_scope, reactivated):
    f = make_finding(active=False, risk_accepted=True, mitigated=mitigated,
                     false_p=false_p, out_of_scope=out_of_scope)
    helper.risk_unaccept(USER, f)
    assert f.risk_accepted is False
    assert f.active is reactivated
    side_effects.remove.assert_called_once_with(f)
    side_effects.endpoints.assert_called_once_with(f, accept_risk=False)
    f.save.assert_called_once_with(dedupe_option=False)
    side_effects.comment.assert_called_once()
    assert "removed a risk exception" in side_effects.notes.objects.create.call_args.kwargs["entry"]


def test_risk_unaccept_options_and_jira(side_effects):
    side_effects.jira.is_keep_in_sync.return_value = True
    f = make_finding(active=False, risk_accepted=True)
    helper.risk_unaccept(None, f, perform_save=False, post_comments=False, reason="r", source="s")
    f.save.assert_not_called()
    side_effects.comment.assert_not_called()
    side_effects.jira.push.assert_called_once_with(f)
    side_effects.notes.objects.create.assert_not_called()


def test_risk_unaccept_note_includes_cause(side_effects):
    f = make_finding(active=False, risk_accepted=True)
    helper.risk_unaccept(USER, f, reason="fixed upstream", source="reimport")
    entry = side_effects.notes.objects.create.call_args.kwargs["entry"]
    assert entry.endswith("(via reimport, reason: fixed upstream)")


@pytest.mark.parametrize(("reason", "source", "expected"), [
    (None, None, ""), ("r", None, " (reason: r)"), (None, "s", " (via s)"), ("r", "s", " (via s, reason: r)"),
])
def test_describe_cause(reason, source, expected):
    assert helper.describe_cause(reason=reason, source=source) == expected


def test_remove_from_any_risk_acceptance():
    ra1, ra2 = mock.MagicMock(), mock.MagicMock()
    f = mock.MagicMock()
    f.risk_acceptance_set.all.return_value = [ra1, ra2]
    helper.remove_from_any_risk_acceptance(f)
    ra1.accepted_findings.remove.assert_called_once_with(f)
    ra2.accepted_findings.remove.assert_called_once_with(f)


@pytest.mark.parametrize("accept", [True, False])
def test_update_endpoint_statuses(accept):
    status = SimpleNamespace(active=None, mitigated=None, risk_accepted=None, last_modified=None,
                             save=mock.Mock())
    f = mock.MagicMock()
    f.status_finding.all.return_value = [status]
    helper.update_endpoint_statuses(f, accept_risk=accept)
    assert status.active is (not accept)
    assert status.mitigated is accept
    assert status.risk_accepted is accept
    assert status.last_modified is not None
    status.save.assert_called_once_with()
