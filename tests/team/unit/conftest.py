"""
Shared fixtures for the team's white-box unit tests.

These tests exercise the server-side business logic of the two selected workflows
(WF1 "Record a finding", WF2 "Triage a finding") without HTTP and, apart from
the recovery suite, without a database: every collaborator that would touch the
DB, JIRA, Celery or notifications is replaced by a test double so each test
isolates one rule and one branch.

Run (inside the django-unittests container, see tests/team/README.md):
    pytest -c tests/team/pytest.ini tests/team/unit
"""
from types import SimpleNamespace

import pytest
from team_doubles import make_finding, make_product


@pytest.fixture
def user():
    return SimpleNamespace(id=7, pk=7, username="sqe_staff", is_superuser=False, is_staff=True)


@pytest.fixture
def superuser():
    return SimpleNamespace(id=1, pk=1, username="admin", is_superuser=True, is_staff=True)


@pytest.fixture
def finding_factory():
    return make_finding


@pytest.fixture
def product_factory():
    return make_product
