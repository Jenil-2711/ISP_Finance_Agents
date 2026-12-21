"""The Gemini client (free tier), the provider setting and the demo fallback (D-061). No key and no network: Gemini is a fake server here."""

import json
from decimal import Decimal

import pytest

from loanpilot import gemini as G
from loanpilot import providers as P
from loanpilot.agent import Budget, HandOverNeeded, RunLog, TemporaryError
from loanpilot.llm import FakeClient, LLMError, LLMResponse, Pricing, ToolCall, Usage
from loanpilot.runtime import AgentRuntime
from loanpilot.store import KnownPersonalData
from loanpilot.tools import Tool, ToolRegistry

FAKE_KEY = "AIza-test-not-a-real-key-000000000000"
SCHEMA = {"type": "object", "properties": {"principal": {"type": "number", "minimum": 1}}, "required": ["principal"], "additionalProperties": False}


class Resp:
    def __init__(self, status, body):
        self.status_code, self._body = status, body

    def json(self):
        return self._body


class FakeHttp:
    """Plays Gemini: answers in order, and records every request (url, headers, body)."""

    def __init__(self, *answers):
        self.answers, self.sent = list(answers), []

    def post(self, url, json=None, headers=None):
        self.sent.append({"url": url, "headers": headers, "body": json})
        item = self.answers.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def ok(parts, finish="STOP", **usage):
    return Resp(200, {"candidates": [{"content": {"role": "model", "parts": parts}, "finishReason": finish}], "modelVersion": "gemini-3.5-flash-lite",
                      "usageMetadata": {"promptTokenCount": 100, "candidatesTokenCount": 20, **usage}})


def err(status, message="", details=()):
    return Resp(status, {"error": {"code": status, "message": message, "details": list(details)}})


def client(tmp_path, *answers, rpd=500, sleeps=None):
    counter = G.DailyCounter(tmp_path / "gemini-requests.json", rpd, today=lambda: "2026-12-20")
    pacer = G.RequestPacer(1000, clock=lambda: 0.0, sleep=lambda s: None)
    record = sleeps if sleeps is not None else []
    return G.GeminiClient(api_key=FAKE_KEY, model="gemini-3.5-flash-lite", pacer=pacer, counter=counter, http=FakeHttp(*answers), sleep=record.append), counter


# ================================================================ our format to Gemini's, and back
def test_tools_go_as_function_declarations_with_our_json_schema_unchanged():
    tools = G.gemini_tools([{"name": "calculate_emi", "description": "EMI", "input_schema": SCHEMA}])
    assert tools == [{"functionDeclarations": [{"name": "calculate_emi", "description": "EMI", "parametersJsonSchema": SCHEMA}]}]
    assert G.gemini_tools([]) == []


def test_geminis_own_turn_goes_back_exactly_as_it_came_thought_signature_included():
    turn = {"role": "model", "parts": [{"functionCall": {"name": "calculate_emi", "args": {"principal": 5}}, "thoughtSignature": "c2lnLTE="}, {"text": "checking"}]}
    messages = [{"role": "user", "content": "hi"},
                {"role": "assistant", "content": [{"type": "tool_use", "id": "gemini-noid-1-0", "name": "calculate_emi", "input": {"principal": 5}}], "provider_turn": turn},
                {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "gemini-noid-1-0", "content": json.dumps({"emi": "1.00"})}]}]
    contents = G.gemini_contents(messages)
    assert contents[0] == {"role": "user", "parts": [{"text": "hi"}]}
    assert contents[1] is turn  # unchanged, never rebuilt
    assert contents[2] == {"role": "user", "parts": [{"functionResponse": {"name": "calculate_emi", "response": {"output": {"emi": "1.00"}}}}]}  # our own id is never sent


def test_a_refused_tool_goes_back_as_an_error_with_the_calls_own_id():
    messages = [{"role": "user", "content": "hi"},
                {"role": "assistant", "content": [{"type": "tool_use", "id": "fc-7", "name": "calculate_emi", "input": {}}]},
                {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "fc-7", "content": "principal is required", "is_error": True}]}]
    contents = G.gemini_contents(messages)
    assert contents[1] == {"role": "model", "parts": [{"functionCall": {"name": "calculate_emi", "args": {}, "id": "fc-7"}}]}
    assert contents[2]["parts"][0]["functionResponse"] == {"name": "calculate_emi", "response": {"error": "principal is required"}, "id": "fc-7"}


def test_an_answer_with_a_call_becomes_our_tool_call_and_keeps_the_turn():
    body = ok([{"text": "Let me check.", "thoughtSignature": "eA=="}, {"functionCall": {"name": "calculate_emi", "args": {"principal": 5}, "id": "fc-1"}},
               {"text": "a thought summary", "thought": True}], thoughtsTokenCount=30, toolUsePromptTokenCount=5)._body
    r = G.from_gemini(body, 1)
    assert r.text == "Let me check." and r.tool_calls == (ToolCall("fc-1", "calculate_emi", {"principal": 5}),) and r.stop_reason == "tool_use"
    assert r.usage == Usage(105, 50) and r.model == "gemini-3.5-flash-lite"  # thinking counts as output
    assert r.as_message()["provider_turn"]["parts"][0]["thoughtSignature"] == "eA=="


@pytest.mark.parametrize("finish, stop", [("STOP", "end_turn"), ("MAX_TOKENS", "max_tokens"), ("SAFETY", "refusal"), ("PROHIBITED_CONTENT", "refusal")])
def test_finish_reasons_map_to_ours(finish, stop):
    assert G.from_gemini(ok([{"text": "x"}], finish)._body, 1).stop_reason == stop


def test_a_blocked_prompt_is_a_refusal_a_malformed_call_is_retried_and_no_answer_is_an_error():
    assert G.from_gemini({"promptFeedback": {"blockReason": "SAFETY"}}, 1).stop_reason == "refusal"
    with pytest.raises(TemporaryError):
        G.from_gemini(ok([], "MALFORMED_FUNCTION_CALL")._body, 1)
    with pytest.raises(LLMError):
        G.from_gemini({"candidates": []}, 1)


# ================================================================ the client: requests, limits and errors
def test_a_request_carries_the_key_only_in_its_header_and_our_system_prompt_and_tools(tmp_path):
    c, counter = client(tmp_path, ok([{"text": "done"}]))
    r = c.complete(system="You are the Planner.", messages=[{"role": "user", "content": "hi"}], tools=[{"name": "t", "description": "d", "input_schema": SCHEMA}], model="claude-sonnet-5-5")
    sent = c.http.sent[0]
    assert r.text == "done" and sent["url"].endswith("/v1beta/models/gemini-3.5-flash-lite:generateContent")  # the agents' Claude name is ignored
    assert sent["headers"]["x-goog-api-key"] == FAKE_KEY and FAKE_KEY not in json.dumps(sent["body"])
    assert sent["body"]["systemInstruction"] == {"parts": [{"text": "You are the Planner."}]} and sent["body"]["generationConfig"]["maxOutputTokens"] == 16000
    assert {k: v for k, v in counter.status().items() if k != "requests_reset_at"} == {"requests_today": 1, "requests_per_day": 500, "requests_warning": False}


def test_too_many_requests_this_minute_waits_as_asked_then_retries(tmp_path):
    sleeps = []
    retry = {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "23s"}
    c, counter = client(tmp_path, err(429, "rate", [retry]), ok([{"text": "done"}]), sleeps=sleeps)
    assert c.complete(system="s", messages=[{"role": "user", "content": "u"}], tools=[]).text == "done"
    assert sleeps == [23.0] and counter.status()["requests_today"] == 2  # a retry is a request too


@pytest.mark.parametrize("status", [429, 500, 503, 504])
def test_a_busy_or_failing_server_twice_is_a_temporary_error_for_the_runtime_to_retry(tmp_path, status):
    c, _ = client(tmp_path, err(status), err(status))
    with pytest.raises(TemporaryError):
        c.complete(system="s", messages=[{"role": "user", "content": "u"}], tools=[])


def test_the_daily_quota_stops_at_once_and_is_remembered_for_the_day(tmp_path):
    daily = {"@type": "type.googleapis.com/google.rpc.QuotaFailure", "violations": [{"quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier"}]}
    c, counter = client(tmp_path, err(429, "quota", [daily]))
    with pytest.raises(G.DailyLimitReached):
        c.complete(system="s", messages=[{"role": "user", "content": "u"}], tools=[])
    assert counter.status()["requests_today"] == 500
    with pytest.raises(G.DailyLimitReached):  # no request is even sent now
        c.complete(system="s", messages=[{"role": "user", "content": "u"}], tools=[])
    assert len(c.http.sent) == 1


def test_our_own_daily_count_stops_before_the_limit_and_warns_from_80_percent(tmp_path):
    c, counter = client(tmp_path, *[ok([{"text": "x"}])] * 5, rpd=5)
    for _ in range(4):
        c.complete(system="s", messages=[{"role": "user", "content": "u"}], tools=[])
    assert {k: v for k, v in counter.status().items() if k != "requests_reset_at"} == {"requests_today": 4, "requests_per_day": 5, "requests_warning": True}
    c.complete(system="s", messages=[{"role": "user", "content": "u"}], tools=[])
    with pytest.raises(G.DailyLimitReached):
        c.complete(system="s", messages=[{"role": "user", "content": "u"}], tools=[])
    assert FAKE_KEY not in (tmp_path / "gemini-requests.json").read_text()


def test_a_new_day_starts_the_count_again(tmp_path):
    day = ["2026-12-20"]
    counter = G.DailyCounter(tmp_path / "c.json", 2, today=lambda: day[0])
    counter.take(), counter.take()
    with pytest.raises(G.DailyLimitReached):
        counter.take()
    day[0] = "2026-12-21"
    assert counter.take() == 1


@pytest.mark.parametrize("status, message, words", [
    (400, f"API key not valid. Please pass a valid API key. {FAKE_KEY}", "API key was refused"),
    (403, "permission denied", "API key was refused"),
    (404, "models/x is not found", "was not found"),
    (400, "Invalid JSON payload", "refused the request (status 400)"),
])
def test_a_refused_key_an_unknown_model_or_a_bad_request_is_an_error_that_never_shows_the_key(tmp_path, status, message, words):
    c, _ = client(tmp_path, err(status, message))
    with pytest.raises(LLMError) as e:
        c.complete(system="s", messages=[{"role": "user", "content": "u"}], tools=[])
    assert words in str(e.value) and FAKE_KEY not in str(e.value)


def test_no_network_is_a_temporary_error(tmp_path):
    import urllib.error

    c, _ = client(tmp_path, urllib.error.URLError("no route"))
    with pytest.raises(TemporaryError):
        c.complete(system="s", messages=[{"role": "user", "content": "u"}], tools=[])


def test_the_pacer_keeps_to_the_per_minute_limit():
    now, slept = [0.0], []

    def sleep(s):
        slept.append(s)
        now[0] += s

    pacer = G.RequestPacer(3, clock=lambda: now[0], sleep=sleep)
    for _ in range(3):
        pacer.wait_turn()
    assert slept == []
    now[0] = 10.0
    pacer.wait_turn()  # the fourth in the same minute waits until the first is a minute old
    assert slept and abs(now[0] - 60.05) < 1e-6


def test_without_a_key_the_client_will_not_start(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(LLMError):
        G.GeminiClient(http=FakeHttp())


# ================================================================ a whole agent turn through the runtime
def test_the_runtime_runs_a_tool_call_on_gemini_and_sends_the_signed_turn_back(tmp_path):
    def emi(principal):
        return {"emi": str(principal)}

    signed = {"functionCall": {"name": "calculate_emi", "args": {"principal": 7}}, "thoughtSignature": "c2lnbmVk"}
    c, _ = client(tmp_path, ok([signed]), ok([{"text": "The EMI is from the engine."}]))
    rt = AgentRuntime(c, ToolRegistry([Tool("calculate_emi", "EMI", SCHEMA, emi, "08 calculate-emi")]), RunLog(tmp_path / "log.jsonl", KnownPersonalData()),
                      Budget(Decimal(1), Decimal(1)), KnownPersonalData(), model="claude-sonnet-5-5", pricing=P.FREE)
    out = rt.run("g1", "You are the Planner.", "What is the EMI?")
    assert out.text == "The EMI is from the engine." and out.tool_results[0]["result"] == {"emi": "7"} and out.cost == 0
    second = c.http.sent[1]["body"]["contents"]
    assert second[1] == {"role": "model", "parts": [signed]}  # the signed turn, unchanged
    assert second[2]["parts"][0]["functionResponse"] == {"name": "calculate_emi", "response": {"output": {"emi": "7"}}}
    assert "gemini-3.5-flash-lite" in (tmp_path / "log.jsonl").read_text() and FAKE_KEY not in (tmp_path / "log.jsonl").read_text()


def test_a_safety_stop_on_gemini_hands_over_never_answers(tmp_path):
    c, _ = client(tmp_path, ok([], "SAFETY"))
    rt = AgentRuntime(c, ToolRegistry(), RunLog(tmp_path / "log.jsonl", KnownPersonalData()), Budget(Decimal(1), Decimal(1)), KnownPersonalData(), model="m", pricing=P.FREE)
    with pytest.raises(HandOverNeeded) as e:
        rt.run("g2", "s", "u")
    assert "declined" in e.value.reason


# ================================================================ choosing the provider, and the demo fallback
@pytest.mark.parametrize("env, provider, live, model", [
    ({}, "demo", False, "demo model"),
    ({"ANTHROPIC_API_KEY": "x"}, "anthropic", True, "claude-sonnet-5-5"),  # as before: a Claude key alone means Claude
    ({"LOANPILOT_PROVIDER": "demo", "ANTHROPIC_API_KEY": "x"}, "demo", False, "demo model"),
    ({"LOANPILOT_PROVIDER": "gemini"}, "gemini", False, "demo model"),  # chosen but no key: demo, and it says why
    ({"LOANPILOT_PROVIDER": "gemini", "GEMINI_API_KEY": "k"}, "gemini", True, "gemini-3.5-flash-lite"),
    ({"LOANPILOT_PROVIDER": "Gemini", "GEMINI_API_KEY": "k", "LOANPILOT_GEMINI_MODEL": "gemini-3.1-flash-lite"}, "gemini", True, "gemini-3.1-flash-lite"),
    ({"LOANPILOT_PROVIDER": "openai"}, "openai", False, "demo model"),
])
def test_the_provider_setting(env, provider, live, model):
    c = P.choose(env)
    assert (c.provider, c.live, c.model) == (provider, live, model) and c.note
    if provider == "gemini" and not live:
        assert "GEMINI_API_KEY is not set" in c.note


def test_gemini_is_free_and_claude_keeps_its_prices():
    assert P.pricing_for(P.choose({"LOANPILOT_PROVIDER": "gemini", "GEMINI_API_KEY": "k"})) == Pricing(Decimal(0), Decimal(0))
    assert P.pricing_for(P.choose({"ANTHROPIC_API_KEY": "x"})) is None and P.pricing_for(P.choose({})) is None


class Failing:
    def __init__(self, exc):
        self.exc, self.calls = exc, 0

    def complete(self, **kw):
        self.calls += 1
        raise self.exc


GEMINI = P.choose({"LOANPILOT_PROVIDER": "gemini", "GEMINI_API_KEY": "k"})


def test_a_failure_on_the_first_call_runs_the_whole_case_on_the_demo_model_and_says_why():
    breaker, live = P._Breaker(), Failing(TemporaryError("Gemini could not be reached: ConnectError"))
    fc = P.FallbackClient(lambda: live, lambda: FakeClient([LLMResponse(text="demo answer")]), GEMINI, breaker)
    assert fc.complete(system="s", messages=[{"role": "user", "content": "u"}], tools=[]).text == "demo answer"
    assert fc.describe() == {"provider": "demo", "model": "demo model", "asked": "gemini", "fallback": "Gemini could not be reached: ConnectError"}
    assert breaker.open_reason() is None  # a network blip does not switch the live AI off for the day


def test_a_used_up_day_never_switches_to_the_demo_model_it_goes_through_so_the_case_pauses():
    breaker = P._Breaker()
    fc = P.FallbackClient(lambda: Failing(G.DailyLimitReached("today's free Gemini requests are used up (500 of 500)")), lambda: FakeClient([LLMResponse(text="d")]), GEMINI, breaker)
    with pytest.raises(G.DailyLimitReached):  # D-066: the orchestrator pauses the case; no other model answers it
        fc.complete(system="s", messages=[{"role": "user", "content": "u"}], tools=[])
    assert breaker.open_reason() is None and not fc.describe().get("fallback")
    made = []
    P.FallbackClient(lambda: made.append(1) or FakeClient([]), lambda: FakeClient([]), GEMINI, breaker)
    assert made == [1]  # a later case still goes to the live AI (it pauses too while the day is used up, and continues when it resets)


def test_a_refused_key_still_switches_to_the_demo_model_for_later_cases_too():
    breaker = P._Breaker()
    fc = P.FallbackClient(lambda: Failing(LLMError("the Gemini API key was refused")), lambda: FakeClient([LLMResponse(text="d")]), GEMINI, breaker)
    fc.complete(system="s", messages=[{"role": "user", "content": "u"}], tools=[])
    assert "refused" in breaker.open_reason()
    made = []
    nxt = P.FallbackClient(lambda: made.append(1), lambda: FakeClient([LLMResponse(text="d")]), GEMINI, breaker)
    assert made == [] and nxt.describe()["fallback"]  # the live AI is not even tried


def test_a_failure_after_the_first_call_is_never_swapped_mid_case():
    class OnceThenFail:
        calls = 0

        def complete(self, **kw):
            self.calls += 1
            if self.calls == 1:
                return LLMResponse(text="first")
            raise TemporaryError("Gemini status 503")

    fc = P.FallbackClient(OnceThenFail, lambda: FakeClient([LLMResponse(text="demo")]), GEMINI, P._Breaker())
    assert fc.complete(system="s", messages=[], tools=[]).text == "first"
    with pytest.raises(TemporaryError):
        fc.complete(system="s", messages=[], tools=[])
    assert fc.describe() == {"provider": "gemini", "model": "gemini-3.5-flash-lite"}


def test_a_live_client_that_cannot_start_falls_back_at_once():
    def no_key():
        raise LLMError("GEMINI_API_KEY is not set")

    fc = P.FallbackClient(no_key, lambda: FakeClient([LLMResponse(text="demo")]), GEMINI, P._Breaker())
    assert fc.complete(system="s", messages=[], tools=[]).text == "demo" and fc.describe()["fallback"] == "GEMINI_API_KEY is not set"


# ================================================================ the website, with Gemini chosen
def test_the_website_on_gemini_falls_back_to_the_demo_model_says_so_and_never_shows_the_key(tmp_path, monkeypatch):
    import sqlite3
    import sys
    from pathlib import Path

    from fastapi.testclient import TestClient

    sys.path.insert(0, str(Path(__file__).parent / "backend"))
    from test_app import OFFER, read_stream, settle, start  # noqa: E402

    from loanpilot.backend.app import create_app
    from loanpilot.service import LoanPilotService

    monkeypatch.setenv("LOANPILOT_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", FAKE_KEY)
    monkeypatch.setattr(P, "BREAKER", P._Breaker())
    monkeypatch.setattr(G, "_SHARED", {})
    monkeypatch.setattr(P, "live_client", lambda choice: Failing(LLMError("the Gemini API key was refused")))
    app = TestClient(create_app(data_dir=tmp_path / "a", svc=LoanPilotService(), news_loop=False))  # no news check against real sites in a test
    h = app.get("/api/health").json()
    assert h["mode"] == "live" and h["provider"] == "gemini" and "Gemini" in h["mode_note"] and h["prices"] == "Gemini free tier: 0 rupees"
    assert (h["requests_today"], h["requests_per_day"]) == (0, 500)
    case_id = start(app, OFFER)
    body = settle(app, case_id)
    assert body["case"]["state"] == "waiting_for_approval" and body["mode"] == "demo"  # the case still runs, on the demo model
    assert body["extra"]["ai"] == {"provider": "demo", "model": "demo model", "asked": "gemini", "fallback": "the Gemini API key was refused"}
    events = [json.loads(e["data"]) for e in read_stream(app, f"/api/cases/{case_id}/stream") if e.get("event") == "ai"]
    assert events and events[0]["fallback"] == "the Gemini API key was refused"
    assert "API key was refused" in app.get("/api/health").json()["fallback"]  # later cases go straight to the demo model, and the footer says so
    everything = json.dumps(h) + json.dumps(body) + (tmp_path / "a" / "run.jsonl").read_text()
    everything += sqlite3.connect(tmp_path / "a" / "loanpilot.db").execute("SELECT group_concat(event) FROM trace").fetchone()[0]
    assert FAKE_KEY not in everything
