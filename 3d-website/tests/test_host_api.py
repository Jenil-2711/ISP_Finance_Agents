"""The hosted backend (host_api.py) lets a page from another address (the Vercel site) call the API and open the live trace.

Run: python3 -m pytest -q 3d-website/tests
"""

import importlib
import sys
from pathlib import Path

from fastapi.testclient import TestClient

HERE = Path(__file__).resolve().parents[1]
VERCEL = "https://loanpilot-example.vercel.app"


def hosted(monkeypatch, tmp_path, origins=None, locked=False):
    monkeypatch.setenv("LOANPILOT_DATA_DIR", str(tmp_path / "data"))
    if locked:
        monkeypatch.setenv("LOANPILOT_SUPABASE_URL", "https://login.example.supabase.co/")
        monkeypatch.setenv("LOANPILOT_SUPABASE_PUBLISHABLE_KEY", "sb_publishable_test")
    else:
        monkeypatch.delenv("LOANPILOT_SUPABASE_URL", raising=False)
        monkeypatch.delenv("LOANPILOT_SUPABASE_PUBLISHABLE_KEY", raising=False)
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


# ---- the sign-in lock: what uses the AI needs a signed-in person ----

def a_case(c):
    borrower = c.get("/api/borrowers?demo_only=true").json()["borrowers"][0]["borrower_id"]
    loan = c.get(f"/api/borrowers/{borrower}").json()["loans"][0]["loan_id"]
    return {"event_type": "bonus", "borrower_id": borrower, "loan_id": loan, "detail": {"amount": "100000"}}


def test_without_the_login_settings_there_is_no_lock(monkeypatch, tmp_path):
    c = hosted(monkeypatch, tmp_path)
    assert c.post("/api/events", json=a_case(c)).status_code == 202


def test_with_the_lock_a_post_without_a_login_is_refused_and_the_page_can_read_why(monkeypatch, tmp_path):
    c = hosted(monkeypatch, tmp_path, origins=VERCEL, locked=True)
    host_api = sys.modules["host_api"]
    asked = []
    monkeypatch.setattr(host_api, "check_token", lambda t: asked.append(t) or "user-1")
    r = c.post("/api/events", json=a_case(c), headers={"Origin": VERCEL})
    assert r.status_code == 401 and r.json()["detail"] == host_api.NEED
    assert r.headers["access-control-allow-origin"] == VERCEL
    r = c.post("/api/events", json=a_case(c), headers={"Origin": VERCEL, "Authorization": "Basic abc"})
    assert r.status_code == 401 and r.json()["detail"] == host_api.NEED
    assert asked == []  # nothing to check, Supabase is not asked
    assert c.get("/api/cases").status_code == 200 and c.get("/api/cases").json()["cases"] == []  # and no case was started


def test_with_the_lock_a_checked_login_gets_through_and_the_trace_streams(monkeypatch, tmp_path):
    c = hosted(monkeypatch, tmp_path, origins=VERCEL, locked=True)
    host_api = sys.modules["host_api"]
    asked = []
    monkeypatch.setattr(host_api, "check_token", lambda t: asked.append(t) or "user-1")
    r = c.post("/api/events", json=a_case(c), headers={"Origin": VERCEL, "Authorization": "Bearer good-token"})
    assert r.status_code == 202, r.text
    assert asked == ["good-token"]
    with c.stream("GET", r.json()["stream"], headers={"Origin": VERCEL}) as s:  # reading stays open: no login needed
        assert "event: end" in "".join(s.iter_text())


def test_with_the_lock_an_expired_login_is_refused(monkeypatch, tmp_path):
    c = hosted(monkeypatch, tmp_path, locked=True)
    host_api = sys.modules["host_api"]
    monkeypatch.setattr(host_api, "check_token", lambda t: None)
    r = c.post("/api/events", json=a_case(c), headers={"Authorization": "Bearer old"})
    assert r.status_code == 401 and r.json()["detail"] == host_api.EXPIRED


def test_with_the_lock_a_login_service_that_does_not_answer_lets_nothing_through(monkeypatch, tmp_path):
    c = hosted(monkeypatch, tmp_path, locked=True)
    host_api = sys.modules["host_api"]

    def down(token):
        raise RuntimeError("connection refused")
    monkeypatch.setattr(host_api, "check_token", down)
    r = c.post("/api/events", json=a_case(c), headers={"Authorization": "Bearer t"})
    assert r.status_code == 503 and r.json()["detail"] == host_api.UNREACHABLE
    assert c.get("/api/cases").json()["cases"] == []


def test_with_the_lock_reading_and_the_preflight_stay_open(monkeypatch, tmp_path):
    c = hosted(monkeypatch, tmp_path, origins=VERCEL, locked=True)
    assert c.get("/api/health").status_code == 200
    assert c.get("/").status_code == 200
    r = c.options("/api/events", headers={"Origin": VERCEL, "Access-Control-Request-Method": "POST",
                                           "Access-Control-Request-Headers": "content-type,authorization"})
    assert r.status_code == 200 and "authorization" in r.headers["access-control-allow-headers"].lower()


class FakeResponse:
    def __init__(self, status, body=None):
        self.status_code, self._body = status, body

    def json(self):
        return self._body


def test_check_token_asks_supabase_once_and_remembers_only_a_hash(monkeypatch, tmp_path):
    hosted(monkeypatch, tmp_path, locked=True)
    host_api = sys.modules["host_api"]
    import httpx
    calls = []

    def fake_get(url, headers, timeout):
        calls.append((url, headers))
        return {"good": FakeResponse(200, {"id": "user-1"}), "bad": FakeResponse(401, {}),
                "down": FakeResponse(500, {})}[headers["Authorization"][7:]]
    monkeypatch.setattr(httpx, "get", fake_get)
    assert host_api.check_token("good") == "user-1"
    assert host_api.check_token("good") == "user-1"
    assert len(calls) == 1
    assert calls[0] == ("https://login.example.supabase.co/auth/v1/user", {"apikey": "sb_publishable_test", "Authorization": "Bearer good"})
    assert "good" not in host_api._seen  # the token itself is never kept
    assert host_api.check_token("bad") is None
    try:
        host_api.check_token("down")
        raise AssertionError("a 500 must not count as a valid or an invalid login")
    except RuntimeError:
        pass


# ---- whose cases and letters: the sphere of the signed-in person (D-070) ----

def accounts(monkeypatch, host_api, tokens):
    monkeypatch.setattr(host_api, "check_token", lambda t: tokens.get(t))


def test_a_signed_in_persons_own_case_is_theirs_alone(monkeypatch, tmp_path):
    c = hosted(monkeypatch, tmp_path, locked=True)
    host_api = sys.modules["host_api"]
    accounts(monkeypatch, host_api, {"tok-a": "user-a", "tok-b": "user-b"})
    nothing = {"cases": [], "letters": [], "loans": [], "borrower_id": None, "about": None}
    assert c.get("/api/me").json() == {"signed_in": False, **nothing}  # no login: nothing, and no refusal
    assert c.get("/api/me", headers={"Authorization": "Bearer tok-a"}).json() == {"signed_in": True, **nothing}
    r = c.post("/api/events", json=a_case(c), headers={"Authorization": "Bearer tok-a"})
    assert r.status_code == 202
    case_id = r.json()["case_id"]
    mine = c.get("/api/me", headers={"Authorization": "Bearer tok-a"}).json()
    assert [x["case_id"] for x in mine["cases"]] == [case_id] and mine["cases"][0]["event_type"] == "bonus"
    assert c.get("/api/me", headers={"Authorization": "Bearer tok-b"}).json()["cases"] == []  # another person never sees it
    assert c.get("/api/me", headers={"Authorization": "Bearer forged"}).json()["signed_in"] is False  # a token Supabase refuses is no one


def test_reading_never_fails_because_the_login_service_is_down(monkeypatch, tmp_path):
    c = hosted(monkeypatch, tmp_path, locked=True)
    host_api = sys.modules["host_api"]

    def down(token):
        raise RuntimeError("connection refused")
    monkeypatch.setattr(host_api, "check_token", down)
    r = c.get("/api/me", headers={"Authorization": "Bearer tok-a"})
    assert r.status_code == 200 and r.json()["signed_in"] is False
    assert c.get("/api/health", headers={"Authorization": "Bearer tok-a"}).status_code == 200


def test_a_browser_cannot_name_its_own_account(monkeypatch, tmp_path):
    """Only Supabase's answer sets the account: no header or state from the request can."""
    c = hosted(monkeypatch, tmp_path, locked=True)
    host_api = sys.modules["host_api"]
    accounts(monkeypatch, host_api, {})
    assert c.get("/api/me", headers={"Authorization": "Bearer user-a", "X-User-Id": "user-a"}).json()["signed_in"] is False


def test_a_confirmed_letter_is_remembered_as_the_persons_with_its_terms_only(monkeypatch, tmp_path):
    c = hosted(monkeypatch, tmp_path, locked=True)
    host_api = sys.modules["host_api"]
    accounts(monkeypatch, host_api, {"tok-a": "user-a"})
    h = {"Authorization": "Bearer tok-a"}
    read = c.post("/api/read-sample/SL0001", headers=h).json()
    session = read["session"]
    if not read["can_confirm"]:  # the demo reader leaves a value open: the person types it from the paper, as on the page
        for f in read["fields"]:
            if f["status"] == "missing":
                c.post(f"/api/{session}/edit", json={"key": f["key"], "value": "0", "reason": "typed from the paper"}, headers=h)
    done = c.post(f"/api/{session}/confirm", headers=h)
    assert done.status_code == 200, done.text
    letters = c.get("/api/me", headers=h).json()["letters"]
    assert [l["letter_id"] for l in letters] == [session]
    terms = letters[0]["terms"]
    assert terms["lender"] and terms["amount"] and set(terms) <= {k for k in read and [f["key"] for f in read["fields"]]}


# ---- LoanPilot Help: signed-in people only, each their own history (D-073) ----

def test_help_needs_a_signed_in_person_and_each_chat_is_their_own(monkeypatch, tmp_path):
    c = hosted(monkeypatch, tmp_path, locked=True)
    host_api = sys.modules["host_api"]
    accounts(monkeypatch, host_api, {"tok-a": "user-a", "tok-b": "user-b"})
    a, b = {"Authorization": "Bearer tok-a"}, {"Authorization": "Bearer tok-b"}
    assert c.get("/api/help").status_code == 401  # no login: no chat, not even an empty one
    assert c.post("/api/help", json={"message": "What is EMI?"}).status_code == 401
    first = c.get("/api/help", headers=a).json()
    assert first["messages"] == [] and first["left_today"] == 30 and first["keep_days"] == 90
    r = c.post("/api/help", json={"message": "Why is my case paused?"}, headers=a).json()
    assert r["kind"] == "demo" and "500 AI requests a day" in r["reply"] and r["left_today"] == 29
    off = c.post("/api/help", json={"message": "How do I bake a cake?"}, headers=a).json()
    assert off["kind"] == "refused" and "outside LoanPilot" in off["reply"]
    assert [m["role"] for m in c.get("/api/help", headers=a).json()["messages"]] == ["you", "help", "you", "help"]
    assert c.get("/api/help", headers=b).json()["messages"] == []  # another person never sees it
    assert c.post("/api/help/clear", headers=a).json() == {"cleared": 4}
    assert c.get("/api/help", headers=a).json()["messages"] == []


def test_help_stops_at_thirty_questions_a_day(monkeypatch, tmp_path):
    c = hosted(monkeypatch, tmp_path, locked=True)
    host_api = sys.modules["host_api"]
    accounts(monkeypatch, host_api, {"tok-a": "user-a"})
    h = {"Authorization": "Bearer tok-a"}
    for _ in range(30):
        assert c.post("/api/help", json={"message": "What is EMI?"}, headers=h).json()["kind"] == "demo"
    last = c.post("/api/help", json={"message": "What is EMI?"}, headers=h).json()
    assert last["kind"] == "limit" and last["left_today"] == 0 and "come back tomorrow" in last["reply"]
