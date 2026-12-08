"""
API & integration test fixtures (pytest + requests, black-box over HTTP).

Prerequisites: DefectDojo running (tests/team/setup/start.sh) and freshly seeded
(tests/team/setup/reset.sh), which writes tests/team/setup/.seed.json.

Every HTTP call goes through `ApiClient`, which records (operation, status, parameters,
body fields and values) for the API coverage report written at the end of the session
(tests/team/reports/api-coverage.md) - see api_coverage.py.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from api_helpers import RECORDER, ROOT, ApiClient, placeholders, substitute, unique_title

SEED_FILE = ROOT / "tests/team/setup/.seed.json"
DATA_FILE = Path(os.environ.get("SQE_TEST_DATA", ROOT / "tests/team/datagen/generated/test_data.json"))


def load_seed() -> dict:
    if not SEED_FILE.exists():
        pytest.exit("tests/team/setup/.seed.json missing - run tests/team/setup/reset.sh first", returncode=2)
    return json.loads(SEED_FILE.read_text())


@pytest.fixture(scope="session")
def seed():
    return load_seed()


@pytest.fixture(scope="session")
def staff(seed):
    return ApiClient(seed["users"]["staff"]["token"], "staff")


@pytest.fixture(scope="session")
def member(seed):
    return ApiClient(seed["users"]["member"]["token"], "member")


@pytest.fixture(scope="session")
def outsider(seed):
    return ApiClient(seed["users"]["outsider"]["token"], "outsider")


@pytest.fixture(scope="session")
def anonymous():
    return ApiClient(None, "anonymous")


@pytest.fixture(scope="session")
def generated():
    return json.loads(DATA_FILE.read_text())


@pytest.fixture
def make_finding(staff, seed, generated):
    """Create a finding through WF1 using the generator's base payload (+ overrides)."""
    def _make(client=None, product="ra_on", **overrides):
        client = client or staff
        base = substitute(generated["operations"]["findings_create"]["base"], placeholders(seed, product))
        body = {**base, "title": unique_title(), **overrides}
        resp = client.post("/api/v2/findings/", body)
        assert resp.status_code == 201, f"setup create failed: {resp.status_code} {resp.text[:300]}"
        return resp.json()
    return _make


def pytest_sessionfinish(session, exitstatus):
    out = ROOT / "tests/team/reports"
    out.mkdir(parents=True, exist_ok=True)
    RECORDER.write(out / "api-coverage.json", out / "api-coverage.md")
