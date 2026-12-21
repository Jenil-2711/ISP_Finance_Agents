"""The hosted backend (host_api.py) lets a page from another address (the Vercel site) call the API and open the live trace.

Run: python3 -m pytest -q 3d-website/tests
"""

import importlib
import sys
from pathlib import Path

from fastapi.testclient import TestClient

HERE = Path(__file__).resolve().parents[1]
VERCEL = "https://loanpilot-example.vercel.app"


def hosted(monkeypatch, tmp_path, origins=None):
    monkeypatch.setenv("LOANPILOT_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("LOANPILOT_PROVIDER", "demo")
    if origins is None:
        monkeypatch.delenv("LOANPILOT_ALLOWED_ORIGINS", raising=False)
    else:
        monkeypatch.setenv("LOANPILOT_ALLOWED_ORIGINS", origins)
    monkeypatch.syspath_prepend(str(HERE))
    for name in ("host_api", "serve_site"):  # a fresh app each time, with this test's settings
        sys.modules.pop(name, None)
    return TestClient(importlib.import_module("host_api").app)


def test_any_address_may_call_by_default(monkeypatch, tmp_path):
    c = hosted(monkeypatch, tmp_path)
    r = c.get("/api/health", headers={"Origin": VERCEL})
    assert r.status_code == 200 and r.json()["status"] == "ok"
    assert r.headers["access-control-allow-origin"] == "*"
    assert "access-control-allow-credentials" not in r.headers


def test_preflight_for_a_json_post(monkeypatch, tmp_path):
    c = hosted(monkeypatch, tmp_path, origins=VERCEL + "/")
    r = c.options("/api/events", headers={"Origin": VERCEL, "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"})
    assert r.status_code == 200
    assert r.headers["access-control-allow-origin"] == VERCEL


def test_an_unlisted_address_gets_no_cors_header(monkeypatch, tmp_path):
    c = hosted(monkeypatch, tmp_path, origins=VERCEL)
    r = c.get("/api/health", headers={"Origin": "https://elsewhere.example"})
    assert "access-control-allow-origin" not in r.headers


def test_a_case_runs_and_its_live_trace_streams_cross_origin(monkeypatch, tmp_path):
    c = hosted(monkeypatch, tmp_path, origins=VERCEL)
    borrower = c.get("/api/borrowers?demo_only=true").json()["borrowers"][0]["borrower_id"]
    loan = c.get(f"/api/borrowers/{borrower}").json()["loans"][0]["loan_id"]
    r = c.post("/api/events", json={"event_type": "bonus", "borrower_id": borrower, "loan_id": loan, "detail": {"amount": "100000"}},
               headers={"Origin": VERCEL})
    assert r.status_code == 202, r.text
    assert r.headers["access-control-allow-origin"] == VERCEL
    with c.stream("GET", r.json()["stream"], headers={"Origin": VERCEL}) as s:
        assert s.headers["access-control-allow-origin"] == VERCEL
        body = "".join(s.iter_text())
    assert "event: end" in body
