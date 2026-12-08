"""
EP and 3-point BVA on every input of the WF1/WF2 endpoints, driven ONLY by the generator
output (tests/team/datagen/generated/test_data.json). One case = one changed field.

Expected outcomes:
  valid      -> 2xx, and the shared record is read back to confirm what was persisted
  invalid    -> 400 naming the field (or 404 for path ids), and read back confirms that
                nothing was created / changed
  fallback   -> 200 and the same result as when the parameter is absent (value ignored)
  empty      -> 200 with zero results (value used literally as a filter)
  not_found  -> 404
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from api_helpers import count_findings, placeholders, read_finding, substitute, unique_title

ROOT = Path(__file__).resolve().parents[3]
DATA = json.loads(Path(os.environ.get("SQE_TEST_DATA", ROOT / "tests/team/datagen/generated/test_data.json")).read_text())
MISSING = "__MISSING__"
NUMERICAL = {"Critical": "S0", "High": "S1", "Medium": "S2", "Low": "S3", "Info": "S4"}


def cases(op_id):
    op = DATA["operations"][op_id]
    return [pytest.param(c, id=c["id"], marks=[getattr(pytest.mark, c["rule"].lower())] if c["rule"] else [])
            for c in op["cases"]]


def with_case(base: dict, case: dict, mapping: dict) -> dict:
    body = substitute(dict(base), mapping)
    if case["value"] == MISSING:
        body.pop(case["field"], None)
    else:
        body[case["field"]] = substitute(case["value"], mapping)
    return body


def assert_field_error(resp, field):
    assert resp.status_code == 400, f"expected 400, got {resp.status_code}: {resp.text[:300]}"
    payload = resp.json()
    # DRF puts field errors under the field name; give a readable failure if it does not
    assert field in json.dumps(payload), f"400 does not name the field '{field}': {payload}"


# ------------------------------------------------------------------ WF1: POST /api/v2/findings/
@pytest.mark.parametrize("case", cases("findings_create"))
def test_create_ep_bva(case, staff, seed):
    op = DATA["operations"]["findings_create"]
    mapping = placeholders(seed, "ra_on")
    body = with_case(op["base"], case, mapping)
    if case["field"] != "title":
        body["title"] = unique_title()
    before = count_findings(staff, seed["products"]["ra_on"]["test"])

    resp = staff.post("/api/v2/findings/", body)

    after = count_findings(staff, seed["products"]["ra_on"]["test"])
    if case["expected"] == "valid":
        assert resp.status_code == 201, f"{case['partition']}: {resp.status_code} {resp.text[:300]}"
        assert after == before + 1
        stored = read_finding(staff, resp.json()["id"])           # read back the shared record
        if case["field"] == "cvssv3_score" and body.get("cvssv3_score") is not None:
            assert stored["cvssv3_score"] == pytest.approx(body["cvssv3_score"])
        if case["field"] == "title":
            assert len(stored["title"]) == len(body["title"].strip())
        assert stored["numerical_severity"] == NUMERICAL[stored["severity"]]   # BR5 derived, not client value
    else:
        assert_field_error(resp, case["field"])
        assert after == before, "rejected request must not create a finding"


# ------------------------------------------------------------------ WF2: PATCH /api/v2/findings/{id}/
@pytest.mark.parametrize("case", cases("findings_partial_update"))
def test_patch_ep_bva(case, staff, seed, make_finding):
    if case["value"] == MISSING:
        pytest.skip("PATCH with an absent optional field is the no-change request - covered by test_repeat_requests")
    finding = make_finding()
    mapping = placeholders(seed, "ra_on", finding["id"])
    before = read_finding(staff, finding["id"])
    if case["location"] == "path":
        target = substitute(case["value"], mapping)
        resp = staff.patch(f"/api/v2/findings/{target}/", {})
        assert resp.status_code == (200 if case["expected"] == "valid" else 404), resp.text[:300]
        after = read_finding(staff, finding["id"])
        assert {k: after[k] for k in before if k not in ("updated", "last_status_update")} == {
            k: before[k] for k in before if k not in ("updated", "last_status_update")
        }, "path-only PATCH changed the finding"
        return
    body = with_case({}, case, mapping)

    resp = staff.patch(f"/api/v2/findings/{finding['id']}/", body)

    after = read_finding(staff, finding["id"])
    if case["expected"] == "valid":
        assert resp.status_code == 200, f"{case['partition']}: {resp.status_code} {resp.text[:300]}"
        field, value = case["field"], body[case["field"]]
        if field in ("active", "verified", "duplicate", "false_p", "out_of_scope", "risk_accepted", "severity"):
            assert after[field] == value
        if field == "cvssv3_score" and value is not None:
            assert after["cvssv3_score"] == pytest.approx(value)
    else:
        assert_field_error(resp, case["field"])
        assert {k: after[k] for k in before if k not in ("updated", "last_status_update")} == \
               {k: before[k] for k in before if k not in ("updated", "last_status_update")}, "rejected PATCH changed the finding"


# ------------------------------------------------------------------ WF2: POST /api/v2/findings/{id}/close/
@pytest.mark.parametrize("case", cases("findings_close_create"))
def test_close_ep_bva(case, staff, seed, make_finding):
    finding = make_finding(active=True)
    mapping = placeholders(seed, "ra_on", finding["id"])
    if case["location"] == "path":
        target = substitute(case["value"], mapping)
        resp = staff.post(f"/api/v2/findings/{target}/close/", {})
        expected = 200 if case["expected"] == "valid" else 404
        assert resp.status_code == expected, resp.text[:300]
        return
    body = with_case({}, case, mapping)
    resp = staff.post(f"/api/v2/findings/{finding['id']}/close/", body)
    after = read_finding(staff, finding["id"])
    if case["expected"] == "valid":
        assert resp.status_code == 200, f"{case['partition']}: {resp.status_code} {resp.text[:300]}"
        assert after["active"] is False
        assert after["is_mitigated"] is body.get("is_mitigated", True)
    else:
        assert_field_error(resp, case["field"])
        assert after["active"] is True, "rejected close changed the finding"


# ------------------------------------------------------------------ GET list (query parameters)
@pytest.mark.parametrize("case", cases("findings_list"))
def test_list_query_ep_bva(case, staff, seed, make_finding):
    test_id = seed["products"]["ra_on"]["test"]
    make_finding(active=True, severity="High")
    mapping = placeholders(seed, "ra_on")
    params = {"test": test_id} if case["field"] != "test" else {}
    if case["value"] != MISSING:
        params[case["field"]] = substitute(case["value"], mapping)
        if isinstance(params[case["field"]], bool):
            params[case["field"]] = str(params[case["field"]]).lower()
    resp = staff.get("/api/v2/findings/", params=params)
    if case["expected"] == "invalid":
        assert_field_error(resp, case["field"])
        return
    assert resp.status_code == 200, resp.text[:300]
    body = resp.json()
    if case["expected"] == "fallback":
        baseline = staff.get("/api/v2/findings/", params={k: v for k, v in params.items() if k != case["field"]},
                             record=False).json()
        assert body["count"] == baseline["count"] and len(body["results"]) == len(baseline["results"])
    elif case["expected"] == "empty":
        assert body["count"] == 0
    elif case["field"] in ("active", "verified", "false_p", "duplicate", "risk_accepted", "is_mitigated") \
            and case["value"] != MISSING:
        assert all(r[case["field"]] is case["value"] for r in body["results"])
    elif case["field"] == "severity" and case["value"] != MISSING:
        assert all(r["severity"] == case["value"] for r in body["results"])
    elif case["field"] == "limit" and case["value"] != MISSING:
        assert len(body["results"]) <= case["value"]


# ------------------------------------------------------------------ GET / DELETE by id (path parameter)
@pytest.mark.parametrize("case", cases("findings_retrieve"))
def test_retrieve_path_ep(case, staff, seed, make_finding):
    finding = make_finding()
    target = substitute(case["value"], placeholders(seed, "ra_on", finding["id"]))
    resp = staff.get(f"/api/v2/findings/{target}/")
    assert resp.status_code == (200 if case["expected"] == "valid" else 404)


@pytest.mark.parametrize("case", cases("findings_destroy"))
def test_destroy_path_ep(case, staff, seed, make_finding):
    finding = make_finding()
    target = substitute(case["value"], placeholders(seed, "ra_on", finding["id"]))
    resp = staff.delete(f"/api/v2/findings/{target}/")
    assert resp.status_code == (204 if case["expected"] == "valid" else 404)
    if case["expected"] == "valid":
        assert staff.get(f"/api/v2/findings/{finding['id']}/", record=False).status_code == 404
