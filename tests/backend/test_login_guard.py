"""The login check (src/loanpilot/backend/login_guard.py): with it on, the API answers only signed-in people; with it off, nothing changes.

Supabase is never called here: the check is given a stand-in, and the real checker is pointed at a small local server that answers like Supabase.
"""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from fastapi.testclient import TestClient

from loanpilot.backend.app import create_app
from loanpilot.backend.login_guard import (
    LoginServiceDown,
    require_login,
    require_login_from_environment,
    settings_from_environment,
    supabase_checker,
)

GOOD = "good-token"
URL = "https://example.supabase.co"
PUBLISHABLE = "sb_publishable_" + "x" * 20


class StandIn:
    """Says yes to GOOD only, counts how often it was asked, and can pretend Supabase is down."""

    def __init__(self):
        self.asked = 0
        self.down = False

    def __call__(self, token):
        self.asked += 1
        if self.down:
            raise LoginServiceDown("pretend")
        return token == GOOD


@pytest.fixture(scope="module")
def plain_app(tmp_path_factory):
    return create_app(data_dir=tmp_path_factory.mktemp("off"))


@pytest.fixture
def guarded(tmp_path):
    app = create_app(data_dir=tmp_path)
    check = StandIn()
    now = [0.0]
    require_login(app, check, remember=300, clock=lambda: now[0])
    return TestClient(app), check, now


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


# ---------------------------------------------------------------- off: nothing changes
def test_off_when_the_environment_says_nothing(plain_app):
    assert require_login_from_environment(plain_app, env={}) is False
    assert plain_app.state.login_required is False
    assert TestClient(plain_app).get("/api/borrowers?demo_only=true").status_code == 200


def test_a_half_made_setting_refuses_to_start():
    with pytest.raises(RuntimeError, match="both"):
        settings_from_environment({"LOANPILOT_SUPABASE_URL": URL})
    with pytest.raises(RuntimeError, match="both"):
        settings_from_environment({"LOANPILOT_SUPABASE_PUBLISHABLE_KEY": PUBLISHABLE})


def test_the_secret_key_is_refused():
    with pytest.raises(RuntimeError, match="never the secret key"):
        settings_from_environment({"LOANPILOT_SUPABASE_URL": URL, "LOANPILOT_SUPABASE_PUBLISHABLE_KEY": "sb_secret_" + "x" * 20})


def test_on_when_both_values_are_set(tmp_path):
    app = create_app(data_dir=tmp_path)
    env = {"LOANPILOT_SUPABASE_URL": f" {URL} ", "LOANPILOT_SUPABASE_PUBLISHABLE_KEY": PUBLISHABLE}
    assert settings_from_environment(env) == (URL, PUBLISHABLE)
    assert require_login_from_environment(app, env=env) is True
    assert app.state.login_required is True
    assert TestClient(app).get("/api/borrowers").status_code == 401  # refused before Supabase is ever asked: no token


# ---------------------------------------------------------------- on
def test_no_token_is_asked_to_sign_in(guarded):
    client, check, _ = guarded
    r = client.get("/api/borrowers?demo_only=true")
    assert r.status_code == 401 and r.json()["detail"] == "Please sign in to use LoanPilot."
    assert check.asked == 0


def test_a_wrong_token_is_refused(guarded):
    client, _, _ = guarded
    r = client.get("/api/borrowers?demo_only=true", headers=bearer("stolen"))
    assert r.status_code == 401 and "sign in again" in r.json()["detail"]


def test_a_signed_in_person_gets_through(guarded):
    client, _, _ = guarded
    r = client.get("/api/borrowers?demo_only=true", headers=bearer(GOOD))
    assert r.status_code == 200 and r.json()


def test_starting_a_case_needs_a_sign_in(guarded):
    client, _, _ = guarded
    body = {"event_type": "rate_change", "borrower_id": "B0005", "loan_id": "LN00005", "detail": {"effective_date": "2026-12-04"}}
    assert client.post("/api/events", json=body).status_code == 401
    assert client.post("/api/events", json=body, headers=bearer(GOOD)).status_code == 202


def test_the_letter_reader_needs_a_sign_in(guarded):
    client, _, _ = guarded
    assert client.get("/api/samples").status_code == 401
    assert client.get("/api/samples", headers=bearer(GOOD)).status_code == 200


def test_health_stays_open(guarded):
    client, check, _ = guarded
    assert client.get("/api/health").status_code == 200
    assert check.asked == 0


def test_pages_outside_the_api_are_not_touched(guarded):
    client, _, _ = guarded
    assert client.get("/").status_code == 200


def test_the_live_trace_takes_the_token_in_its_address(guarded):
    client, _, _ = guarded
    body = {"event_type": "rate_change", "borrower_id": "B0005", "loan_id": "LN00005", "detail": {"effective_date": "2026-12-04"}}
    case_id = client.post("/api/events", json=body, headers=bearer(GOOD)).json()["case_id"]
    assert client.get(f"/api/cases/{case_id}/stream").status_code == 401
    with client.stream("GET", f"/api/cases/{case_id}/stream?after=0&access_token={GOOD}") as r:
        assert r.status_code == 200
        text = "".join(r.iter_text())
    assert "event: end" in text


def test_only_the_live_trace_may_carry_the_token_in_its_address(guarded):
    client, _, _ = guarded
    assert client.get(f"/api/borrowers?access_token={GOOD}").status_code == 401


def test_login_service_down_refuses_and_says_so(guarded):
    client, check, _ = guarded
    check.down = True
    r = client.get("/api/borrowers", headers=bearer(GOOD))
    assert r.status_code == 503 and "could not be reached" in r.json()["detail"]


def test_a_confirmed_token_is_remembered_for_a_while(guarded):
    client, check, now = guarded
    for _ in range(3):
        assert client.get("/api/borrowers?demo_only=true", headers=bearer(GOOD)).status_code == 200
    assert check.asked == 1
    now[0] += 301
    assert client.get("/api/borrowers?demo_only=true", headers=bearer(GOOD)).status_code == 200
    assert check.asked == 2


def test_a_refused_token_is_not_remembered(guarded):
    client, check, _ = guarded
    client.get("/api/borrowers", headers=bearer("stolen"))
    client.get("/api/borrowers", headers=bearer("stolen"))
    assert check.asked == 2


# ---------------------------------------------------------------- the real checker, against a server that answers like Supabase
class FakeSupabase(BaseHTTPRequestHandler):
    seen: list = []

    def do_GET(self):
        FakeSupabase.seen.append((self.path, self.headers.get("apikey"), self.headers.get("Authorization")))
        auth = self.headers.get("Authorization", "")
        code, body = {"Bearer good-token": (200, {"id": "u1"}), "Bearer broken": (500, {})}.get(auth, (401, {"msg": "bad jwt"}))
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def fake_supabase():
    server = HTTPServer(("127.0.0.1", 0), FakeSupabase)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


def test_the_real_checker_asks_supabase_who_the_token_belongs_to(fake_supabase):
    check = supabase_checker(fake_supabase + "/", PUBLISHABLE)
    assert check(GOOD) is True
    assert FakeSupabase.seen[-1] == ("/auth/v1/user", PUBLISHABLE, f"Bearer {GOOD}")
    assert check("stolen") is False


def test_the_real_checker_treats_a_supabase_error_as_down(fake_supabase):
    with pytest.raises(LoginServiceDown):
        supabase_checker(fake_supabase, PUBLISHABLE)("broken")


def test_the_real_checker_treats_no_answer_as_down():
    with pytest.raises(LoginServiceDown):
        supabase_checker("http://127.0.0.1:9", PUBLISHABLE, timeout=1)(GOOD)
