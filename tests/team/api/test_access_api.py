"""
Role-based access decisions through the API (complements the Playwright UI checks).

OS authorization model at the baseline commit (dojo/authorization/authorization.py):
  staff   (is_staff)           view/add/edit everything; the only non-superuser who may delete
  member  (product authorized) view/add/edit findings of authorized products; no delete
  outsider (no membership)     cannot see or change the product's findings
  anonymous                    rejected (403: SessionAuthentication is the first authenticator)
"""
from __future__ import annotations

import pytest

from api_helpers import read_finding, unique_title

pytestmark = pytest.mark.access


def test_anonymous_is_rejected(anonymous):
    assert anonymous.get("/api/v2/findings/").status_code in (401, 403)


def test_member_may_create_in_authorized_product(member, seed):
    p = seed["products"]["ra_on"]
    body = {"test": p["test"], "title": unique_title("ACL"), "severity": "Low", "numerical_severity": "S3",
            "description": "member create", "active": True, "verified": False, "found_by": [seed["test_type_id"]]}
    assert member.post("/api/v2/findings/", body).status_code == 201


def test_member_may_close_but_not_delete(member, staff, make_finding):
    f = make_finding()
    assert member.post(f"/api/v2/findings/{f['id']}/close/", {}).status_code == 200
    assert member.delete(f"/api/v2/findings/{f['id']}/").status_code == 403
    assert read_finding(staff, f["id"])["id"] == f["id"]          # still exists


def test_staff_may_delete(staff, make_finding):
    f = make_finding()
    assert staff.delete(f"/api/v2/findings/{f['id']}/").status_code == 204


def test_outsider_cannot_see_or_create(outsider, seed):
    hidden = seed["products"]["hidden"]
    assert outsider.get(f"/api/v2/findings/{hidden['finding']}/").status_code == 404
    listing = outsider.get("/api/v2/findings/", params={"test": seed["products"]["ra_on"]["test"]})
    assert listing.status_code in (200, 400)
    if listing.status_code == 200:
        assert listing.json()["count"] == 0
    body = {"test": seed["products"]["ra_on"]["test"], "title": unique_title("ACL"), "severity": "Low",
            "numerical_severity": "S3", "description": "x", "active": True, "verified": False,
            "found_by": [seed["test_type_id"]]}
    assert outsider.post("/api/v2/findings/", body).status_code in (400, 403)


def test_member_cannot_reach_unauthorized_product(member, seed):
    hidden = seed["products"]["hidden"]
    assert member.get(f"/api/v2/findings/{hidden['finding']}/").status_code == 404
    assert member.post(f"/api/v2/findings/{hidden['finding']}/close/", {}).status_code == 404
