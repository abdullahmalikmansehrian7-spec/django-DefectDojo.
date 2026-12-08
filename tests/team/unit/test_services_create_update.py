"""
Statement + branch coverage of the WF1/WF2 write service dojo/finding/services.py
(create_finding, update_finding, delete_finding, process_note_added and helpers).

The pure create-service body is exercised without its database transaction wrapper;
actual rollback is verified separately in the PostgreSQL recovery tests.
All collaborators that reach the DB, JIRA, Celery or notifications are patched, so each
test drives one branch and asserts the observable effect (call made / not made, field
written, exception type and message).
"""
from types import SimpleNamespace
from unittest import mock

import pytest
from django.db import DatabaseError
from django.test import override_settings
from rest_framework.exceptions import ValidationError

from dojo.finding import services
from team_doubles import make_finding, make_product

S = "dojo.finding.services."


@pytest.fixture
def collaborators():
    """Patch every side-effecting collaborator of the service module."""
    with mock.patch(S + "Finding") as finding_cls, \
            mock.patch(S + "save_cwes") as save_cwes, \
            mock.patch(S + "save_vulnerability_ids") as save_vids, \
            mock.patch(S + "set_found_by_locking_finding_first") as set_found_by, \
            mock.patch(S + "jira_services") as jira, \
            mock.patch(S + "dojo_dispatch_task") as dispatch, \
            mock.patch(S + "reverse", return_value="/finding/1") as reverse, \
            mock.patch(S + "get_object_or_none") as get_obj:
        jira.is_keep_in_sync.return_value = False
        jira.push.return_value = (True, "")
        new = finding_cls.return_value
        new.id = 101
        new.pk = 101
        new.title = "SQL Injection"
        get_obj.side_effect = lambda model, pk: SimpleNamespace(pk=pk, model=model.__name__)
        yield SimpleNamespace(Finding=finding_cls, new=new, save_cwes=save_cwes, save_vids=save_vids,
                              set_found_by=set_found_by, jira=jira, dispatch=dispatch,
                              reverse=reverse, get_obj=get_obj)


def a_test(simple_ra=False):
    return SimpleNamespace(engagement=SimpleNamespace(product=make_product(simple_ra=simple_ra)))


USER = SimpleNamespace(id=7, pk=7, username="sqe_staff", is_superuser=False)


# ---------------------------------------------------------------- severity rule (BR5)
@pytest.mark.br5
@pytest.mark.parametrize("severity", ["Info", "Low", "Medium", "High", "Critical", None])
def test_validate_severity_accepts_valid_and_absent(severity):
    services._validate_severity(severity)


@pytest.mark.br5
@pytest.mark.parametrize("severity", ["critical", "Severe", "", "S0"])
def test_validate_severity_rejects_other_values(severity):
    with pytest.raises(ValidationError) as excinfo:
        services._validate_severity(severity)
    assert "Severity must be one of the following" in str(excinfo.value.detail["severity"][0])


# ---------------------------------------------------------------- create_finding (WF1)
def test_create_minimal_finding_defaults_reporter_and_notifies(collaborators):
    data = {"title": "SQL Injection", "severity": "High", "description": "d", "active": True,
            "verified": False, "cvssv3_score": None, "push_to_jira": True, "test": "dropped"}
    result = services.create_finding.__wrapped__(test=a_test(), data=data, user=USER)

    assert result is collaborators.new
    kwargs = collaborators.Finding.call_args.kwargs
    assert kwargs["reporter"] is USER                      # reporter defaults to the acting user
    assert "cvssv3_score" not in kwargs                    # None scalars are not passed
    assert "push_to_jira" not in kwargs
    assert kwargs["test"] != "dropped"                     # special keys are filtered out
    assert collaborators.new.unsaved_vulnerability_ids == []
    collaborators.new.save.assert_called_once_with()
    collaborators.save_cwes.assert_called_once_with(collaborators.new)
    collaborators.set_found_by.assert_not_called()
    collaborators.save_vids.assert_not_called()
    collaborators.jira.push.assert_not_called()            # push_to_jira argument defaults False
    assert collaborators.dispatch.call_args.kwargs["event"] == "finding_added"
    assert collaborators.dispatch.call_args.kwargs["finding_id"] == 101


def test_create_with_all_optional_relations(collaborators):
    data = {"title": "XSS", "severity": "Medium", "description": "d", "active": True, "verified": True,
            "reporter": 9, "mitigated_by": 3, "found_by": [1, 2], "tags": ["sqe"]}
    with override_settings(EDITABLE_MITIGATED_DATA=True):
        superuser = SimpleNamespace(id=1, is_superuser=True)
        services.create_finding.__wrapped__(test=a_test(), data=data, user=superuser, push_to_jira=True,
                                vulnerability_ids=["CVE-2026-0001", "GHSA-x"], cwes=[79, 80])

    kwargs = collaborators.Finding.call_args.kwargs
    assert kwargs["reporter"].pk == 9
    assert kwargs["cve"] == "CVE-2026-0001"                 # first vulnerability id persisted as cve
    assert kwargs["cwe"] == 79                              # first cwe mirrored when no scalar cwe
    assert collaborators.new.mitigated_by.pk == 3
    assert collaborators.new.unsaved_vulnerability_ids == ["CVE-2026-0001", "GHSA-x"]
    assert [t.pk for t in collaborators.set_found_by.call_args.args[1]] == [1, 2]
    collaborators.save_vids.assert_called_once_with(collaborators.new, ["CVE-2026-0001", "GHSA-x"])
    assert collaborators.new.unsaved_cwes == [79, 80]
    assert collaborators.new.tags == ["sqe"]
    assert collaborators.new.save.call_count == 2           # second save persists tags
    collaborators.jira.push.assert_called_once_with(collaborators.new)


def test_create_explicit_cwe_wins_over_cwes_list(collaborators):
    data = {"title": "t", "severity": "Low", "description": "d", "active": True, "verified": False, "cwe": 89}
    services.create_finding.__wrapped__(test=a_test(), data=data, user=USER, cwes=[79])
    assert collaborators.Finding.call_args.kwargs["cwe"] == 89


def test_create_rejects_unknown_reporter(collaborators):
    collaborators.get_obj.side_effect = lambda model, pk: None
    with pytest.raises(ValidationError) as excinfo:
        services.create_finding.__wrapped__(test=a_test(), data={"severity": "Low", "reporter": 999}, user=USER)
    assert "user 999 does not exist" in str(excinfo.value.detail["reporter"][0])
    collaborators.Finding.assert_not_called()


def test_create_rejects_unknown_found_by_test_type(collaborators):
    def lookup(model, pk):
        return None if model.__name__ == "Test_Type" else SimpleNamespace(pk=pk)
    collaborators.get_obj.side_effect = lookup
    with pytest.raises(ValidationError) as excinfo:
        services.create_finding.__wrapped__(test=a_test(), data={"severity": "Low", "found_by": [55]}, user=USER)
    assert "Test_Type 55 does not exist" in str(excinfo.value.detail["found_by"][0])


@pytest.mark.br2
def test_create_enforces_status_invariants_before_saving(collaborators):
    with pytest.raises(ValidationError):
        services.create_finding.__wrapped__(test=a_test(), data={"severity": "Low", "active": True, "duplicate": True}, user=USER)
    collaborators.Finding.assert_not_called()


@pytest.mark.br3
def test_create_risk_accepted_requires_simple_ra_product(collaborators):
    with pytest.raises(ValidationError):
        services.create_finding.__wrapped__(test=a_test(simple_ra=False), data={"severity": "Low", "risk_accepted": True}, user=USER)
    services.create_finding.__wrapped__(test=a_test(simple_ra=True),
                            data={"severity": "Low", "risk_accepted": True, "active": False}, user=USER)
    collaborators.Finding.assert_called_once()


def test_create_concurrent_delete_maps_to_409(collaborators):
    collaborators.save_cwes.side_effect = DatabaseError("fk")
    with mock.patch(S + "finding_deleted_mid_write", return_value=True), \
            pytest.raises(services.FindingDeletedDuringCreateError):
        services.create_finding.__wrapped__(test=a_test(), data={"severity": "Low"}, user=USER)
    assert services.FindingDeletedDuringCreateError.status_code == 409


def test_create_other_database_errors_propagate(collaborators):
    collaborators.save_cwes.side_effect = DatabaseError("disk full")
    with mock.patch(S + "finding_deleted_mid_write", return_value=False), \
            pytest.raises(DatabaseError, match="disk full"):
        services.create_finding.__wrapped__(test=a_test(), data={"severity": "Low"}, user=USER)


@pytest.mark.parametrize(("fk", "vanished", "exists", "expected"), [
    (True, False, False, True),
    (False, True, False, True),
    (True, False, True, False),   # finding still there -> real defect, not the race
    (False, False, False, False),
])
def test_finding_deleted_mid_write(fk, vanished, exists, expected):
    with mock.patch(S + "is_foreign_key_conflict", return_value=fk), \
            mock.patch(S + "is_vanished_row_error", return_value=vanished), \
            mock.patch(S + "Finding") as finding_cls:
        finding_cls.objects.filter.return_value.exists.return_value = exists
        assert services.finding_deleted_mid_write(DatabaseError("x"), 5) is expected


# ---------------------------------------------------------------- update_finding (WF2)
def test_update_simple_field_change(collaborators):
    finding = make_finding()
    services.update_finding(finding, changes={"title": "New title", "severity": "Critical"}, user=USER)
    assert finding.title == "New title"
    assert finding.severity == "Critical"
    finding.save.assert_called_once_with()
    collaborators.save_cwes.assert_not_called()
    collaborators.jira.push.assert_not_called()


def test_update_invalid_severity_is_rejected(collaborators):
    finding = make_finding()
    with pytest.raises(ValidationError):
        services.update_finding(finding, changes={"severity": "Urgent"}, user=USER)
    finding.save.assert_not_called()


@pytest.mark.br4
def test_update_patch_defaults_come_from_instance(collaborators):
    """PATCH {duplicate: true} on an ACTIVE finding must be rejected (A taken from instance)."""
    finding = make_finding(active=True)
    with pytest.raises(ValidationError, match="Duplicate findings"):
        services.update_finding(finding, changes={"duplicate": True}, user=USER)


@pytest.mark.br3
@pytest.mark.br4
def test_update_risk_accept_calls_simple_risk_accept(collaborators):
    finding = make_finding(active=True, simple_ra=True)
    with mock.patch("dojo.risk_acceptance.helper.simple_risk_accept") as accept, \
            mock.patch("dojo.risk_acceptance.helper.risk_unaccept") as unaccept:
        services.update_finding(finding, changes={"risk_accepted": True, "active": False}, user=USER)
    accept.assert_called_once_with(USER, finding)
    unaccept.assert_not_called()


@pytest.mark.br4
def test_update_risk_unaccept_calls_risk_unaccept(collaborators):
    finding = make_finding(active=False, risk_accepted=True, simple_ra=True)
    with mock.patch("dojo.risk_acceptance.helper.simple_risk_accept") as accept, \
            mock.patch("dojo.risk_acceptance.helper.risk_unaccept") as unaccept:
        services.update_finding(finding, changes={"risk_accepted": False}, user=USER)
    unaccept.assert_called_once_with(USER, finding)
    accept.assert_not_called()


@pytest.mark.br3
@pytest.mark.parametrize(("changes", "finding_kwargs"), [
    ({"risk_accepted": "yes"}, {}),                                           # not a bool -> no-op
    ({"title": "x"}, {}),                                                      # key absent -> no-op
    ({"risk_accepted": True, "active": False}, {"active": False, "risk_accepted": True, "simple_ra": True}),  # already accepted
    ({"risk_accepted": False}, {"active": True}),                              # unaccept but not accepted
], ids=["non-bool", "absent", "already-accepted", "unaccept-not-accepted"])
def test_process_risk_acceptance_no_op_paths(collaborators, changes, finding_kwargs):
    finding = make_finding(**finding_kwargs)
    with mock.patch("dojo.risk_acceptance.helper.simple_risk_accept") as accept, \
            mock.patch("dojo.risk_acceptance.helper.risk_unaccept") as unaccept:
        services._process_risk_acceptance(finding, changes, USER)
    accept.assert_not_called()
    unaccept.assert_not_called()


@pytest.mark.br3
def test_process_risk_acceptance_active_in_request_blocks_accept():
    finding = make_finding(active=False, simple_ra=True)
    with mock.patch("dojo.risk_acceptance.helper.simple_risk_accept") as accept:
        services._process_risk_acceptance(finding, {"risk_accepted": True, "active": True}, USER)
    accept.assert_not_called()


@pytest.mark.br3
def test_process_risk_acceptance_product_disabled_blocks_accept():
    finding = make_finding(active=False, simple_ra=False)
    with mock.patch("dojo.risk_acceptance.helper.simple_risk_accept") as accept:
        services._process_risk_acceptance(finding, {"risk_accepted": True}, USER)
    accept.assert_not_called()


def test_update_relations_reporter_mitigated_by_found_by_tags(collaborators):
    finding = make_finding()
    with override_settings(EDITABLE_MITIGATED_DATA=True):
        services.update_finding(
            finding, user=SimpleNamespace(id=1, is_superuser=True),
            changes={"reporter": 9, "mitigated_by": 3, "found_by": [4], "tags": ["a", "b"]},
            vulnerability_ids=["CVE-2026-1"], push_to_jira=True)
    assert finding.reporter.pk == 9
    assert finding.mitigated_by.pk == 3
    assert [t.pk for t in collaborators.set_found_by.call_args.args[1]] == [4]
    collaborators.save_vids.assert_called_once_with(finding, ["CVE-2026-1"])
    assert finding.tags == ["a", "b"]
    assert finding.save.call_count == 2
    collaborators.jira.push.assert_called_once_with(finding, force_sync=True)


def test_update_clears_mitigated_by_found_by_and_tags(collaborators):
    finding = make_finding()
    services.update_finding(finding, changes={"mitigated_by": None, "found_by": [], "tags": None}, user=USER)
    assert finding.mitigated_by is None
    finding.found_by.clear.assert_called_once_with()
    collaborators.set_found_by.assert_not_called()
    assert finding.tags == []


def test_update_cwes_list_mirrors_first_entry_when_no_scalar(collaborators):
    finding = make_finding()
    finding.cwe = 0
    services.update_finding(finding, changes={}, user=USER, cwes=[352, 79])
    assert finding.cwe == 352
    assert finding.unsaved_cwes == [352, 79]
    collaborators.save_cwes.assert_called_once_with(finding)


def test_update_explicit_scalar_cwe_stays_primary(collaborators):
    finding = make_finding()
    services.update_finding(finding, changes={"cwe": 89}, user=USER, cwes=[352])
    assert finding.cwe == 89


def test_update_none_scalar_cwe_is_not_explicit(collaborators):
    finding = make_finding()
    services.update_finding(finding, changes={"cwe": None}, user=USER, cwes=[352])
    assert finding.cwe == 352


def test_update_scalar_cwe_only_resyncs_rows(collaborators):
    finding = make_finding()
    services.update_finding(finding, changes={"cwe": 22}, user=USER)
    collaborators.save_cwes.assert_called_once_with(finding)


def test_update_keep_in_sync_push_failure_is_validation_error(collaborators):
    collaborators.jira.is_keep_in_sync.return_value = True
    collaborators.jira.push.return_value = (False, "JIRA unavailable")
    with pytest.raises(ValidationError, match="JIRA unavailable"):
        services.update_finding(make_finding(), changes={"title": "x"}, user=USER)


def test_update_unknown_mitigated_by_user(collaborators):
    collaborators.get_obj.side_effect = lambda model, pk: None
    with override_settings(EDITABLE_MITIGATED_DATA=True), pytest.raises(ValidationError):
        services.update_finding(make_finding(), changes={"mitigated_by": 404},
                                user=SimpleNamespace(id=1, is_superuser=True))


# ---------------------------------------------------------------- delete / notes
@pytest.mark.parametrize("push", [None, True, False])
def test_delete_passes_jira_tristate(push):
    finding = make_finding()
    services.delete_finding(finding, user=USER, push_to_jira=push)
    finding.delete.assert_called_once_with(push_to_jira=push)


@pytest.mark.parametrize(("has_issue", "has_group_issue", "target"), [
    (True, False, "finding"), (False, True, "group"), (False, False, None),
])
@pytest.mark.parametrize("with_request", [True, False], ids=["request", "no-request"])
def test_process_note_added(has_issue, has_group_issue, target, with_request):
    finding = make_finding()
    finding.has_jira_issue = has_issue
    finding.has_jira_group_issue = has_group_issue
    note = SimpleNamespace(date="2026-11-20")
    request = mock.MagicMock() if with_request else None
    with mock.patch(S + "get_current_request", return_value=request), \
            mock.patch(S + "process_tag_notifications") as tags, \
            mock.patch(S + "reverse", return_value="/finding/42"), \
            mock.patch(S + "jira_services") as jira:
        services.process_note_added(finding, note, user=USER)
    assert finding.last_reviewed == "2026-11-20"
    assert finding.last_reviewed_by is USER
    assert tags.called is with_request
    if target == "finding":
        jira.add_comment.assert_called_once_with(finding, note)
    elif target == "group":
        jira.add_comment.assert_called_once_with(finding.finding_group, note)
    else:
        jira.add_comment.assert_not_called()
