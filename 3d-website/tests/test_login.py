"""The website server switches the login check on from the environment, and the website sends the person's token with its API calls.

Run: python3 -m pytest -q 3d-website/tests
"""

import importlib
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
SITE_JS = ROOT / "3d-website" / "site" / "js"


def load_serve_site(monkeypatch, tmp_path, env):
    monkeypatch.setenv("LOANPILOT_DATA_DIR", str(tmp_path))
    for k in ("LOANPILOT_SUPABASE_URL", "LOANPILOT_SUPABASE_PUBLISHABLE_KEY"):
        monkeypatch.delenv(k, raising=False)
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    monkeypatch.syspath_prepend(str(ROOT / "3d-website"))
    sys.modules.pop("serve_site", None)
    return importlib.import_module("serve_site").app


def test_off_by_default_so_the_laptop_works_as_before(monkeypatch, tmp_path):
    app = load_serve_site(monkeypatch, tmp_path, {})
    client = TestClient(app)
    assert client.get("/api/borrowers?demo_only=true").status_code == 200
    assert client.get("/").status_code == 200


def test_on_when_the_two_supabase_values_are_set(monkeypatch, tmp_path):
    app = load_serve_site(monkeypatch, tmp_path, {"LOANPILOT_SUPABASE_URL": "https://example.supabase.co",
                                                  "LOANPILOT_SUPABASE_PUBLISHABLE_KEY": "sb_publishable_" + "x" * 20})
    client = TestClient(app)
    assert client.get("/api/borrowers?demo_only=true").status_code == 401
    assert client.get("/api/health").status_code == 200
    assert client.get("/").status_code == 200  # the pages themselves still load, so the login page can be shown


def test_the_website_sends_the_token():
    api = (SITE_JS / "api.js").read_text(encoding="utf-8")
    auth = (SITE_JS / "auth.js").read_text(encoding="utf-8")
    assert "Authorization: `Bearer ${token}`" in api
    assert "fetch(url(path), await withLogin(init))" in api
    assert "&access_token=${encodeURIComponent(token)}" in api  # the live trace, which cannot send headers
    assert "accessToken," in auth and "currentToken()" in auth
