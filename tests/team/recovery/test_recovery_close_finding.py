"""
Section 5 - controlled failure-and-recovery test for a state-changing operation.

Operation: closing a finding (WF2), dojo/finding/helper.py::close_finding - the code path
shared by POST /api/v2/findings/{id}/close/ and the UI close form.

Fault injection: the JIRA integration (a dependency of the write - `_save_finding_with_jira_sync`
looks up the JIRA instance before it saves the finding) becomes unavailable and raises
ConnectionError BEFORE the finding row is written. We then
  1. verify the persisted state after the failure (finding still open, no orphan note),
  2. restore the dependency and retry the same request,
  3. assert the expected final state with no duplicate records (exactly one closing note).

A second scenario injects a database failure into WF1 (create) after the finding row is
saved but before its child rows are, and checks that a retry does not leave two findings.

Runs with a real PostgreSQL test database (pytest-django) inside the django-unittests container.
An outer per-test rollback isolates fixtures; nested savepoints still exercise the
actual atomic rollback on failure. This avoids upstream unmanaged-table TRUNCATE
failures during transactional-test teardown. External commit durability is not tested.
"""
from __future__ import annotations

from datetime import timedelta
from unittest import mock

import pytest
from django.db import DatabaseError
from django.utils import timezone

from dojo.finding import helper as finding_helper
from dojo.finding import services
from dojo.models import Dojo_User, Engagement, Finding, Notes, Product, Product_Type, Test, Test_Type

NOTE = "SQE recovery: closing reason R-1"


@pytest.fixture
def world(db):
    user = Dojo_User.objects.create(username="sqe_recovery", is_staff=True)
    pt = Product_Type.objects.create(name="SQE-Recovery-Org")
    product = Product.objects.create(name="SQE-Recovery", description="synthetic", prod_type=pt)
    now = timezone.now()
    eng = Engagement.objects.create(name="rec", product=product, target_start=now.date(),
                                    target_end=(now + timedelta(days=5)).date())
    tt, _ = Test_Type.objects.get_or_create(name="Manual Code Review")
    test = Test.objects.create(engagement=eng, test_type=tt, target_start=now, target_end=now + timedelta(days=5))
    finding = Finding(test=test, title="Recovery target", severity="High", description="synthetic",
                      active=True, verified=False, reporter=user)
    finding.save()
    return {"user": user, "test": test, "finding": finding}


def close(finding, user):
    finding_helper.close_finding(
        finding=finding, user=user, is_mitigated=True, mitigated=None, mitigated_by=None,
        false_p=False, out_of_scope=False, duplicate=False, note_entry=NOTE, note_type=None,
    )


@pytest.mark.django_db
def test_close_survives_dependency_outage_and_retry_leaves_no_duplicates(world):
    user, fid = world["user"], world["finding"].pk

    # 1) dependency outage before the write completes
    with mock.patch("dojo.finding.helper.jira_services.get_instance",
                    side_effect=ConnectionError("JIRA unavailable")), \
            pytest.raises(ConnectionError):
        close(Finding.objects.get(pk=fid), user)

    after_failure = Finding.objects.get(pk=fid)
    assert after_failure.active is True, "a failed close must not leave the finding closed"
    assert after_failure.is_mitigated is False
    assert after_failure.mitigated is None
    orphan_notes = Notes.objects.filter(entry=NOTE).count()
    assert orphan_notes == 0, f"failed close left {orphan_notes} orphan note(s) behind (partial write)"

    # 2) dependency restored -> retry the same request
    close(Finding.objects.get(pk=fid), user)

    # 3) expected final state, no duplicate records
    final = Finding.objects.get(pk=fid)
    assert final.active is False
    assert final.is_mitigated is True
    assert final.mitigated is not None
    assert final.mitigated_by_id == user.pk
    assert final.notes.filter(entry=NOTE).count() == 1
    assert Notes.objects.filter(entry=NOTE).count() == 1
    assert Finding.objects.filter(test=world["test"]).count() == 1


@pytest.mark.django_db
def test_create_db_failure_then_retry_leaves_exactly_one_finding(world):
    user, test = world["user"], world["test"]
    data = {"title": "Recovery create", "severity": "Low", "description": "d", "active": True, "verified": False}
    before = Finding.objects.filter(test=test).count()

    with mock.patch("dojo.finding.services.save_cwes", side_effect=DatabaseError("connection lost")), \
            mock.patch("dojo.finding.services.dojo_dispatch_task"), \
            pytest.raises(DatabaseError):
        services.create_finding(test=test, data=dict(data), user=user)

    with mock.patch("dojo.finding.services.dojo_dispatch_task"):
        services.create_finding(test=test, data=dict(data), user=user)        # client retries

    titles = list(Finding.objects.filter(test=test).values_list("title", flat=True))
    assert len(titles) == before + 1, f"retry after a failed create left {len(titles) - before} findings: {titles}"
