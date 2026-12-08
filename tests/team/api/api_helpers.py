"""HTTP client and helpers shared by the API tests (plain module, importable from tests)."""
from __future__ import annotations

import os
import re
import uuid
from pathlib import Path

import requests

from api_coverage import CoverageRecorder

ROOT = Path(__file__).resolve().parents[3]
SPEC_FILE = ROOT / "tests/team/datagen/openapi/findings-api.yaml"
BASE_URL = os.environ.get("DD_BASE_URL", "http://localhost:8080").rstrip("/")
RECORDER = CoverageRecorder(SPEC_FILE)


class ApiClient:
    def __init__(self, token: str | None, role: str):
        self.role = role
        self.s = requests.Session()
        if token:
            self.s.headers["Authorization"] = f"Token {token}"
        self.s.headers["Accept"] = "application/json"

    def request(self, method, path, *, params=None, json_body=None, record=True):
        url = BASE_URL + path
        resp = self.s.request(method, url, params=params, json=json_body, timeout=30)
        if record:
            RECORDER.record(method, path, params or {}, json_body, resp)
        return resp

    def get(self, path, **kw):
        return self.request("GET", path, **kw)

    def post(self, path, body=None, **kw):
        return self.request("POST", path, json_body=body, **kw)

    def patch(self, path, body=None, **kw):
        return self.request("PATCH", path, json_body=body, **kw)

    def delete(self, path, **kw):
        return self.request("DELETE", path, **kw)


def unique_title(prefix="SQE"):
    return f"{prefix} {uuid.uuid4().hex[:10]}"


def placeholders(seed, product="ra_on", finding_id=None):
    p = seed["products"][product]
    return {"test": p["test"], "test_type": seed["test_type_id"], "finding": finding_id}


def substitute(value, mapping):
    """Replace "{{name}}" placeholders produced by the generator."""
    if isinstance(value, str):
        m = re.fullmatch(r"\{\{(\w+)\}\}", value)
        if m:
            return mapping[m.group(1)]
        return value
    if isinstance(value, list):
        return [substitute(v, mapping) for v in value]
    if isinstance(value, dict):
        return {k: substitute(v, mapping) for k, v in value.items()}
    return value


def count_findings(client, test_id, **filters):
    resp = client.get("/api/v2/findings/", params={"test": test_id, "limit": 1, **filters}, record=False)
    assert resp.status_code == 200, resp.text[:300]
    return resp.json()["count"]


def read_finding(client, fid):
    resp = client.get(f"/api/v2/findings/{fid}/", record=False)
    assert resp.status_code == 200, resp.text[:300]
    return resp.json()
