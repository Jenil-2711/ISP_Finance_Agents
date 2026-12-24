"""The backend (plan items 6.1 to 6.3): endpoints, the live stream, storage, the person-only decision, the values only a person can give.

Every case runs on the labelled demo model (no AI key), so all of it is offline and deterministic. It proves the backend joins the pieces
correctly and keeps its promises; it does not show how the live AI behaves.
"""

import json
import sqlite3
import sys
import threading
import time
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).parent.parent / "workflow"))
from stand_in import StandIn  # noqa: E402

from loanpilot.backend.app import create_app  # noqa: E402
from loanpilot.service import LoanPilotService  # noqa: E402

RATE = {"event_type": "rate_change", "borrower_id": "B0005", "loan_id": "LN00005", "detail": {"effective_date": "2026-12-04"}}
OFFER = {"event_type": "new_offer", "borrower_id": "B0001", "loan_id": "LN00001", "detail": {"offer_id": "any"}}
BONUS = {"event_type": "bonus", "borrower_id": "B0004", "loan_id": "LN00004", "detail": {"amount": "200000"}}


FAKE_KEY = "sk-" + "ant-" + "not-a-real-key-" + "0" * 12  # built from pieces so this file holds nothing that looks like a secret


@pytest.fixture(scope="module")
def svc():
    return LoanPilotService()


@pytest.fixture(autouse=True)
def clean_facts(svc):
    yield
    svc.person_facts.clear()


@pytest.fixture
def app(svc, tmp_path):
    return create_app(data_dir=tmp_path / "data", svc=svc)


@pytest.fixture
def client(app):
    return TestClient(app)


def settle(client, case_id, timeout=90):
    """Wait until the case is no longer queued or running."""
    end = time.time() + timeout
    while time.time() < end:
        body = client.get(f"/api/cases/{case_id}").json()
        if not body["running"] and body["case"]["state"] not in ("new", "analysing"):
            return body
        time.sleep(0.05)
    raise AssertionError(f"{case_id} did not settle; last seen: {body['case']['state']}, running={body['running']}")


def start(client, event):
    r = client.post("/api/events", json=event)
    assert r.status_code == 202, r.text
    return r.json()["case_id"]


def read_stream(client, url, headers=None):
    events, current = [], {}
    with client.stream("GET", url, headers=headers or {}) as r:
        assert r.status_code == 200 and r.headers["content-type"].startswith("text/event-stream")
        for line in r.iter_lines():
            if line.startswith(":"):
                continue
            if not line:
                if current:
                    events.append(current)
                current = {}
                continue
            key, _, value = line.partition(": ")
            current[key] = value
    return events


# ================================================================ health and the mode
def test_health_says_it_is_in_demo_mode_with_no_key_and_never_shows_a_key(svc, tmp_path, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    client = TestClient(create_app(data_dir=tmp_path / "a", svc=svc))
    h = client.get("/api/health").json()
    assert h["status"] == "ok" and h["mode"] == "demo" and "scripted stand-in" in h["mode_note"] and h["dataset_version"] and h["cost_today"] == "0"
    assert h["prices"].startswith("Claude Sonnet 5.5 list price at 90 rupees per dollar") and set(h["cases"]) >= {"waiting_for_approval", "handed_over"}
    assert (h["cap_per_run"], h["cap_per_day"]) == ("50", "500")  # the caps set on 20 Dec 2026, in rupees
    assert h["currency"] == "rupees"  # the system uses rupees only (D-051)


def test_cost_events_and_saved_cost_are_in_rupees_and_say_so(client):
    case_id = start(client, OFFER)
    settle(client, case_id)
    costs = [json.loads(e["data"]) for e in read_stream(client, f"/api/cases/{case_id}/stream") if e.get("event") == "cost"]
    assert costs and all(c["currency"] == "rupees" and Decimal(c["run_total"]) >= 0 for c in costs)


def test_a_key_in_the_environment_selects_live_mode_and_never_appears_in_any_response(svc, tmp_path, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", FAKE_KEY)
    client = TestClient(create_app(data_dir=tmp_path / "a", svc=svc, client_factory=lambda: StandIn(svc)))  # a stand-in plays the live AI here: no network in tests
    h = client.get("/api/health").json()
    assert h["mode"] == "live" and "Claude API" in h["mode_note"]
    case_id = start(client, OFFER)
    body = settle(client, case_id)
    everything = json.dumps(h) + json.dumps(body) + "".join(e.get("data", "") for e in read_stream(client, f"/api/cases/{case_id}/stream"))
    assert FAKE_KEY not in everything
    assert FAKE_KEY not in (tmp_path / "a" / "run.jsonl").read_text() and FAKE_KEY not in sqlite3.connect(tmp_path / "a" / "loanpilot.db").execute("SELECT group_concat(event) FROM trace").fetchone()[0]


# ================================================================ portfolio, loans, charts, rules
def test_the_portfolio_lists_borrowers_in_pages_and_the_eight_demo_cases(client):
    first = client.get("/api/borrowers?limit=5").json()
    assert first["total"] == 1000 and len(first["borrowers"]) == 5 and first["borrowers"][0]["borrower_id"] == "B0001"
    assert {"employment_type", "monthly_net_income", "credit_score", "open_loans"} <= set(first["borrowers"][0])
    second = client.get("/api/borrowers?limit=5&offset=5").json()
    assert second["borrowers"][0]["borrower_id"] == "B0006"
    demo = client.get("/api/borrowers?demo_only=true").json()
    assert demo["total"] == 8 and [b["demo_case_id"] for b in demo["borrowers"]] == [f"DC0{i}" for i in range(1, 9)]
    assert len(client.get("/api/borrowers?limit=100000").json()["borrowers"]) == 200  # a page is never unbounded


def test_a_borrower_shows_their_loans_burden_warnings_and_cases(client):
    d = client.get("/api/borrowers/B0007").json()
    assert d["borrower"]["borrower_id"] == "B0007" and "emi_share_pct" in d["borrower"] and "affordability" in d["borrower"]
    assert {l["loan_type"] for l in d["loans"]} == {"personal", "home", "car"} and d["cases"] == []  # DC07: three loans
    start_id = start(client, {"event_type": "borrower_question", "borrower_id": "B0007", "detail": {"topic": "loan_order", "amount": "300000"}})
    settle(client, start_id)
    assert client.get("/api/borrowers/B0007").json()["cases"] == [{"case_id": start_id, "state": "waiting_for_approval", "event_type": "borrower_question"}]
    assert client.get("/api/borrowers/B9999").status_code == 404


def test_a_loan_shows_its_rate_story_and_its_current_baseline(client):
    d = client.get("/api/loans/LN00005").json()
    assert d["loan"]["loan_id"] == "LN00005" and d["loan"]["rate_type"] and d["baseline"] is None
    assert "benchmark" in json.dumps(d["loan"]).lower() or "rate" in json.dumps(d["loan"]).lower()
    assert client.get("/api/loans/LN99999").status_code == 404


def test_the_chart_endpoints_return_ready_to_plot_series_from_the_engine(client, svc):
    c = client.get("/api/loans/LN00005/charts").json()
    assert c["balance"] and c["interest_principal"] and c["emi_vs_tenure"] and "assumption" in c
    assert c["balance"][0].keys() >= {"month"} or len(c["balance"][0]) >= 2
    s = client.get("/api/loans/LN00001/charts/scenarios").json()
    assert s["loan_id"] == "LN00001" and s["rows"]
    offer = svc.better_offers("LN00001")["scan"].candidates[0].offer_id
    r = client.get(f"/api/loans/LN00001/charts/refinance/{offer}").json()
    assert r["offer_id"] == offer and r["series"] and r["break_even_month"] is not None  # DC01: switching pays
    assert client.get("/api/loans/LN00001/charts/refinance/NOPE").status_code == 404
    assert client.get("/api/loans/LN99999/charts").status_code == 404


def test_the_rules_panel_shows_every_rule_with_its_verification_status(client):
    d = client.get("/api/rules/LN00005").json()
    rules = d["allowed"]["rules"]
    assert d["loan_id"] == "LN00005" and d["category"] and rules
    assert all("rule_id" in r and "status" in r for r in rules)
    assert client.get("/api/rules/LN99999").status_code == 404


def test_the_rules_panel_shows_what_the_contract_says_against_what_the_rules_allow(client):
    biz = client.get("/api/rules/LN00010").json()  # DC08: a business loan sanctioned after 1 Jan 2026 by an NBFC-ML, up to Rs 50 lakh
    assert biz["nbfc_layer"] == "NBFC-ML" and biz["allowed"]["part_prepayment_pct"] == "0" and biz["allowed"]["lock_in_end"] is None
    assert biz["contract"] == {"part_prepayment_charge_pct": "3.50", "foreclosure_charge_pct": "3.50", "lock_in_months": "6"}
    assert [b["rule_id"] for b in biz["breaches"]] == ["R5", "R5", "R5"] and {b["term"] for b in biz["breaches"]} >= {"lock_in_months = 6"}
    fixed = client.get("/api/rules/LN00003").json()  # DC03: a fixed loan, the charge is allowed
    assert fixed["allowed"]["part_prepayment_pct"] == "3.50" and fixed["breaches"] == [] and fixed["allowed"]["lock_in_end"] == "2026-09-12"
    for d in (biz, fixed):
        assert [r["rule_id"] for r in d["rules"]] == [f"R{i}" for i in range(1, 9)]  # every rule, with its status
        assert {r["rule_id"]: r["status"] for r in d["rules"]}["R8"] == "secondary sources only"
        assert {r["rule_id"] for r in d["rules"] if r["used_for_this_loan"]} >= {x["rule_id"] for x in d["allowed"]["rules"]}


# ================================================================ events, cases and the live stream
def test_an_event_starts_a_case_that_runs_in_the_background_and_waits_for_the_person(client):
    r = client.post("/api/events", json=RATE)
    assert r.status_code == 202 and r.json()["mode"] == "demo" and r.json()["stream"] == f"/api/cases/{r.json()['case_id']}/stream"
    body = settle(client, r.json()["case_id"])
    c = body["case"]
    assert c["state"] == "waiting_for_approval" and c["proposal"]["numbers_verified"] and c["decision"] is None and body["mode"] == "demo"
    assert body["extra"]["route"] == ["monitor", "scenario", "planner", "explainer", "number_check", "approval"]
    assert body["extra"]["options"][c["proposal"]["recommended"]]["decisions"][0]["figures"]["emi"] == "38367.77"
    assert client.get("/api/cases?state=waiting_for_approval").json()["cases"][0]["case_id"] == r.json()["case_id"]
    assert client.get("/api/cases?borrower_id=B0001").json()["cases"] == []


def test_the_stream_sends_every_step_in_order_numbered_and_ends_when_the_case_settles(client):
    case_id = start(client, RATE)
    events = read_stream(client, f"/api/cases/{case_id}/stream")
    kinds = [e["event"] for e in events]
    assert kinds[0] == "case_state" and kinds[-1] == "end" and json.loads(events[-1]["data"]) == {"case_id": case_id, "state": "waiting_for_approval"}
    ids = [int(e["id"]) for e in events if "id" in e]
    assert ids == list(range(1, len(ids) + 1))
    data = [json.loads(e["data"]) for e in events if "id" in e]
    assert [d["step"] for d in data if d["kind"] == "step" and d["status"] == "done"] == ["monitor", "scenario", "planner", "explainer", "number_check"]
    assert {d["agent"] for d in data if "agent" in d} == {"monitor", "scenario", "planner", "explainer"}
    assert any(d["kind"] == "tool_call" and d["tool"] == "record_recommendation" for d in data) and any(d["kind"] == "number_check" and d["passed"] for d in data)
    assert data[-1] == {**data[-1], "kind": "case_state", "to": "waiting_for_approval"}


def test_a_stream_that_reconnects_gets_only_what_it_missed(client):
    case_id = start(client, OFFER)
    everything = read_stream(client, f"/api/cases/{case_id}/stream")
    total = len([e for e in everything if "id" in e])
    rest = read_stream(client, f"/api/cases/{case_id}/stream", headers={"Last-Event-ID": "5"})
    assert [int(e["id"]) for e in rest if "id" in e] == list(range(6, total + 1))
    assert [int(e["id"]) for e in read_stream(client, f"/api/cases/{case_id}/stream?after={total - 1}") if "id" in e] == [total]
    assert read_stream(client, f"/api/cases/{case_id}/stream?after={total}")[-1]["event"] == "end"
    assert client.get("/api/cases/CASE-9999/stream").status_code == 404


def test_bad_events_are_refused_and_open_no_case(client):
    assert client.post("/api/events", json={**RATE, "event_type": "earthquake"}).status_code == 422
    assert client.post("/api/events", json={"event_type": "letter_uploaded", "borrower_id": "B0001"}).status_code == 422
    assert client.post("/api/events", json={**RATE, "borrower_id": "B9999"}).status_code == 404
    assert client.post("/api/events", json={**RATE, "loan_id": "LN99999"}).status_code == 404
    assert client.post("/api/events", json={**RATE, "borrower_id": "B0001"}).status_code == 422  # LN00005 is not B0001's
    assert client.post("/api/events", json={"borrower_id": "B0001"}).status_code == 422
    assert client.get("/api/cases").json()["cases"] == []
    assert client.get("/api/cases/CASE-0001").status_code == 404


def test_a_question_with_no_topic_is_handed_over_asking_which(client):
    case_id = start(client, {"event_type": "borrower_question", "borrower_id": "B0007", "detail": {"text": "what now?"}})
    c = settle(client, case_id)["case"]
    assert c["state"] == "handed_over" and "'refinance'" in c["history"][-1]["note"] and c["checkpoint_id"]


# ================================================================ the decision: only a person, final, recorded
def test_the_person_approves_and_the_plan_becomes_the_baseline(client):
    case_id = start(client, RATE)
    settle(client, case_id)
    r = client.post(f"/api/cases/{case_id}/decision", json={"outcome": "approve"})
    assert r.status_code == 200 and r.json()["case"]["state"] == "approved"
    decision = r.json()["case"]["decision"]
    assert decision["decision_id"].startswith("DEC-") and decision["baselines"] == ["BL-0001"]
    assert client.get("/api/loans/LN00005").json()["baseline"]["decision_id"] == decision["decision_id"]
    assert client.get(f"/api/cases/{case_id}").json()["case"]["state"] == "approved"


def test_a_decision_is_final_and_the_rules_hold(client):
    case_id = start(client, RATE)
    settle(client, case_id)
    assert client.post(f"/api/cases/{case_id}/decision", json={"outcome": "reject"}).status_code == 409  # a rejection needs a reason
    assert client.post(f"/api/cases/{case_id}/decision", json={"outcome": "maybe"}).status_code == 409
    assert client.post(f"/api/cases/{case_id}/decision", json={"outcome": "change", "chosen": "never shown"}).status_code == 409
    assert client.get(f"/api/cases/{case_id}").json()["case"]["state"] == "waiting_for_approval"  # none of those decided anything
    assert client.post(f"/api/cases/{case_id}/decision", json={"outcome": "reject", "reason": "not now"}).json()["case"]["state"] == "rejected"
    for outcome in ("approve", "reject"):
        assert client.post(f"/api/cases/{case_id}/decision", json={"outcome": outcome, "reason": "again"}).status_code == 409
    assert client.get("/api/loans/LN00005").json()["baseline"] is None  # a rejection saves no baseline
    assert client.post("/api/cases/CASE-9999/decision", json={"outcome": "approve"}).status_code == 404
    assert client.get(f"/api/cases/{case_id}/decision").status_code == 405  # a decision is made by posting it, nothing else


def test_a_case_still_running_or_handed_over_cannot_be_decided(client):
    case_id = start(client, {"event_type": "borrower_question", "borrower_id": "B0007", "detail": {}})
    settle(client, case_id)
    assert client.post(f"/api/cases/{case_id}/decision", json={"outcome": "approve"}).status_code == 409


def test_personal_data_in_the_persons_reason_is_refused_and_nothing_is_decided(client):
    case_id = start(client, RATE)
    settle(client, case_id)
    r = client.post(f"/api/cases/{case_id}/decision", json={"outcome": "reject", "reason": "call me on 9876543210"})
    assert r.status_code == 422 and "personal data" in r.json()["detail"]
    assert client.get(f"/api/cases/{case_id}").json()["case"]["state"] == "waiting_for_approval"


# ================================================================ the values only a person can give
def test_a_handed_over_bonus_asks_for_the_return_then_resumes_once_the_person_gives_it(client):
    case_id = start(client, BONUS)
    c = settle(client, case_id)["case"]
    assert c["state"] == "handed_over" and "the return you expect from investing" in c["history"][-1]["note"]
    r = client.post("/api/facts/investment-return", json={"borrower_id": "B0004", "annual_return_pct": "8", "return_basis": "before tax"})
    assert r.status_code == 200 and r.json() == {"saved": True, "borrower_id": "B0004", "annual_return_pct": "8", "return_basis": "before tax"}
    seen_before = len(client.app.state.store.trace(case_id))  # a stream opened from here shows only the new run
    resumed = client.post(f"/api/cases/{case_id}/resume")
    assert resumed.status_code == 202 and resumed.json()["stream"] == f"/api/cases/{case_id}/stream?after={seen_before}"
    final = settle(client, case_id)["case"]
    assert final["state"] == "waiting_for_approval" and [h["to"] for h in final["history"]] == ["analysing", "handed_over", "analysing", "waiting_for_approval"]


def test_only_a_handed_over_case_can_be_resumed(client):
    case_id = start(client, RATE)
    settle(client, case_id)
    assert client.post(f"/api/cases/{case_id}/resume").status_code == 409
    assert client.post("/api/cases/CASE-9999/resume").status_code == 404


def test_the_values_a_person_gives_are_checked_and_never_assumed(client):
    bad = [("/api/facts/investment-return", {"borrower_id": "B0004", "annual_return_pct": "50", "return_basis": "before tax"}, 422),
           ("/api/facts/investment-return", {"borrower_id": "B0004", "annual_return_pct": "-1", "return_basis": "before tax"}, 422),
           ("/api/facts/investment-return", {"borrower_id": "B0004", "annual_return_pct": "8", "return_basis": "whenever"}, 422),
           ("/api/facts/investment-return", {"borrower_id": "B0004", "annual_return_pct": "lots", "return_basis": "before tax"}, 422),
           ("/api/facts/investment-return", {"borrower_id": "B9999", "annual_return_pct": "8", "return_basis": "before tax"}, 404),
           ("/api/facts/conversion-fee", {"loan_id": "LN00001", "fee": "-5"}, 422),
           ("/api/facts/conversion-fee", {"loan_id": "LN00001", "fee": "NaN"}, 422),
           ("/api/facts/conversion-fee", {"loan_id": "LN00001", "fee": "a lot"}, 422),
           ("/api/facts/conversion-fee", {"loan_id": "LN99999", "fee": "100"}, 404),
           ("/api/facts/conversion-fee", {"fee": "100"}, 422)]
    for path, body, status in bad:
        assert client.post(path, json=body).status_code == status, (path, body)
    assert client.app.state.svc.person_facts == {} and client.app.state.store.facts() == []  # a refused value is not kept


def test_what_the_person_gave_survives_a_restart(svc, tmp_path):
    first = TestClient(create_app(data_dir=tmp_path / "d", svc=svc))
    assert first.post("/api/facts/conversion-fee", json={"loan_id": "LN00001", "fee": 7500}).status_code == 200
    assert first.post("/api/facts/investment-return", json={"borrower_id": "B0004", "annual_return_pct": 9, "return_basis": "after tax"}).status_code == 200
    svc.person_facts.clear()  # the old process is gone
    TestClient(create_app(data_dir=tmp_path / "d", svc=svc))  # a new one over the same file
    assert svc.person_facts[("conversion_fee", "LN00001")] == Decimal("7500")
    assert svc.person_facts[("investment_return", "B0004")] == (Decimal("9"), "after tax")


# ================================================================ storage and restart
def test_a_case_cut_off_by_a_restart_is_handed_over_and_can_be_resumed(svc, tmp_path):
    first = create_app(data_dir=tmp_path / "d", svc=svc)
    o = first.state.orchestrator
    from loanpilot.workflow.orchestrator import Event

    case = o.create(Event("new_offer", "B0001", "LN00001", {}))
    cut = first.state.store.load_case(case.case_id)
    cut.start("system")
    first.state.store.save_case(cut)  # the process died here: analysing, nothing decided
    second = TestClient(create_app(data_dir=tmp_path / "d", svc=svc))  # the restart
    c = second.get(f"/api/cases/{case.case_id}").json()["case"]
    assert c["state"] == "handed_over" and "the process stopped" in c["history"][-1]["note"] and c["checkpoint_id"]
    assert second.post(f"/api/cases/{case.case_id}/resume").status_code == 202
    assert settle(second, case.case_id)["case"]["state"] == "waiting_for_approval"


def test_a_case_cut_off_before_it_ever_ran_is_also_handed_over_after_a_restart(svc, tmp_path):
    first = create_app(data_dir=tmp_path / "d", svc=svc)
    from loanpilot.workflow.orchestrator import Event

    case = first.state.orchestrator.create(Event("new_offer", "B0001", "LN00001", {}))  # opened, then the process died before running it
    second = TestClient(create_app(data_dir=tmp_path / "d", svc=svc))
    c = second.get(f"/api/cases/{case.case_id}").json()["case"]
    assert c["state"] == "handed_over" and "before this case was analysed" in c["history"][-1]["note"] and c["checkpoint_id"]
    assert second.post(f"/api/cases/{case.case_id}/resume").status_code == 202
    assert settle(second, case.case_id)["case"]["state"] == "waiting_for_approval"


def test_decisions_and_baselines_are_in_the_sqlite_file_and_survive_a_restart(svc, tmp_path):
    first = TestClient(create_app(data_dir=tmp_path / "d", svc=svc))
    case_id = start(first, RATE)
    settle(first, case_id)
    first.post(f"/api/cases/{case_id}/decision", json={"outcome": "approve"})
    again = TestClient(create_app(data_dir=tmp_path / "d", svc=svc))
    assert again.get(f"/api/cases/{case_id}").json()["case"]["state"] == "approved"
    assert again.get("/api/loans/LN00005").json()["baseline"]["baseline_id"] == "BL-0001"
    db = sqlite3.connect(tmp_path / "d" / "loanpilot.db")
    assert {t[0] for t in db.execute("SELECT name FROM sqlite_master WHERE type='table'")} >= {"cases", "decisions", "baselines", "checkpoints", "trace", "person_facts"}
    assert db.execute("SELECT COUNT(*) FROM decisions").fetchone()[0] == 1


# ================================================================ safety and trust
def test_the_cost_cap_stops_a_case_and_hands_over_and_the_day_total_is_shown(svc, tmp_path):
    client = TestClient(create_app(data_dir=tmp_path / "d", svc=svc, cap_per_run=Decimal("0.00003")))
    case_id = start(client, RATE)
    c = settle(client, case_id)["case"]
    assert c["state"] == "handed_over" and "cost cap" in c["history"][-1]["note"]
    assert Decimal(client.get("/api/health").json()["cost_today"]) > 0


def test_a_phone_number_in_a_free_text_field_reaches_neither_the_model_nor_the_database_nor_the_stream(svc, tmp_path):
    seen = []

    def factory():
        model = StandIn(svc)
        seen.append(model)
        return model

    client = TestClient(create_app(data_dir=tmp_path / "d", svc=svc, client_factory=factory))
    case_id = start(client, {**OFFER, "detail": {"text": "my number is 9876543210, should I switch?"}})
    settle(client, case_id)
    streamed = "".join(e.get("data", "") for e in read_stream(client, f"/api/cases/{case_id}/stream"))
    db = sqlite3.connect(tmp_path / "d" / "loanpilot.db")
    stored = "".join(str(row[0]) for table in ("cases", "case_extras", "trace", "checkpoints") for row in db.execute(f"SELECT * FROM {table}"))
    assert "9876543210" not in seen[0].everything_sent + streamed + stored + (tmp_path / "d" / "run.jsonl").read_text()


def test_nothing_in_the_backend_can_move_money_or_switch_a_loan(client):
    paths = {(m, r.path) for r in client.app.routes for m in getattr(r, "methods", set()) or set()}
    forbidden = ("pay", "transfer", "sign", "apply", "switch", "disburse", "prepay")
    for _, path in paths:
        assert not any(word in path.lower() for word in forbidden), path


def test_several_cases_at_once_all_finish_and_stay_apart(client):
    events = [RATE, OFFER, {**OFFER, "borrower_id": "B0002", "loan_id": "LN00002"}, {**OFFER, "borrower_id": "B0006", "loan_id": "LN00006"},
              {"event_type": "borrower_question", "borrower_id": "B0007", "detail": {"topic": "loan_order", "amount": "300000"}}]
    ids, lock = [], threading.Lock()

    def post(e):
        case_id = start(client, e)
        with lock:
            ids.append(case_id)

    threads = [threading.Thread(target=post, args=(e,)) for e in events]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert len(set(ids)) == 5, f"the five posts gave these case ids: {ids}"
    states = {i: settle(client, i)["case"] for i in ids}
    where = {i: (c["borrower_id"], c["state"], c["history"][-1]["note"][:160]) for i, c in states.items()}  # shown if an assertion fails
    assert all(c["state"] == "waiting_for_approval" for c in states.values()), where
    assert sorted(c["borrower_id"] for c in states.values()) == ["B0001", "B0002", "B0005", "B0006", "B0007"], where


# ================================================================ one app for all the agents
def test_the_document_readers_routes_are_part_of_the_same_app_and_unchanged(client):
    assert client.get("/api/samples").status_code == 200 and client.get("/api/demos").status_code == 200
    page = client.get("/upload")  # screen 9 now lives at /upload; the home page is the portfolio
    assert page.status_code == 200 and "text/html" in page.headers["content-type"] and "/api/read" in page.text
    r = client.post("/api/read-sample/SL0001")
    assert r.status_code == 200 and r.json()  # a sample letter is read on the demo reader, as before
    assert client.get("/openapi.json").status_code == 200 and len([r for r in client.app.routes if getattr(r, "path", "") == "/openapi.json"]) == 1


def test_importing_the_module_builds_nothing_until_the_app_is_asked_for():
    import importlib

    import loanpilot.backend.app as module

    module = importlib.reload(module)
    assert module._APP is None


# ================================================================ real prices and caps (set 20 Dec 2026)
def test_the_default_prices_are_sonnet_5_5s_list_price_at_90_rupees_a_dollar():
    from loanpilot.llm import DEFAULT_PRICING, MODEL_STRONG, USD_TO_INR, Usage

    assert MODEL_STRONG == "claude-sonnet-5-5" and USD_TO_INR == Decimal("90")  # the model every agent uses, and the owner's rate
    assert (DEFAULT_PRICING.input_per_mtok, DEFAULT_PRICING.output_per_mtok) == (Decimal("180"), Decimal("900"))  # $2 and $10 per million tokens
    assert DEFAULT_PRICING.cost(Usage(10_000, 2_000)) == Decimal("3.6")  # 1.80 for the input and 1.80 for the output, in rupees


def test_the_caps_default_to_50_a_run_and_500_a_day_and_an_empty_setting_counts_as_not_set(svc, tmp_path, monkeypatch):
    monkeypatch.setenv("LOANPILOT_COST_CAP_PER_RUN", "")  # as copied from .env.example
    monkeypatch.setenv("LOANPILOT_COST_CAP_PER_DAY", "")
    h = TestClient(create_app(data_dir=tmp_path / "e", svc=svc)).get("/api/health").json()
    assert (h["cap_per_run"], h["cap_per_day"]) == ("50", "500")
    monkeypatch.setenv("LOANPILOT_COST_CAP_PER_RUN", "10")
    monkeypatch.setenv("LOANPILOT_PRICE_INPUT_PER_MTOK", "200")
    monkeypatch.setenv("LOANPILOT_PRICE_OUTPUT_PER_MTOK", "1000")
    h = TestClient(create_app(data_dir=tmp_path / "f", svc=svc)).get("/api/health").json()
    assert h["cap_per_run"] == "10" and h["prices"] == "from the environment"  # the environment still overrides both


# ================================================================ D-066: a case paused at the AI's daily limit continues by itself
def test_a_case_paused_at_the_daily_limit_is_shown_as_paused_and_continued_by_the_resumer(svc, tmp_path):
    import sys

    sys.path.insert(0, str(Path(__file__).parents[1] / "workflow"))
    from test_pause_and_continue import FreeTier

    tier = FreeTier(svc, 2)
    client = TestClient(create_app(data_dir=tmp_path / "p", svc=svc, client_factory=tier.client, mode="live", resume_every=0))
    case_id = client.post("/api/events", json={"event_type": "new_offer", "borrower_id": "B0001", "loan_id": "LN00001", "detail": {}}).json()["case_id"]
    body = settle(client, case_id)
    assert body["case"]["state"] == "paused" and body["extra"]["paused"]["answers_saved"] == 2
    assert client.get("/api/health").json()["cases"]["paused"] == 1
    assert client.app.state.resume_paused() == [case_id]  # the stand-in has no daily count to read, so the resumer tries ...
    again = settle(client, case_id)
    assert again["case"]["state"] == "paused" and again["extra"]["paused"]["answers_saved"] == 2 and tier.asked == 2  # ... and it pauses again, losing nothing
    tier.reset()  # midnight
    assert client.app.state.resume_paused() == [case_id]
    done = settle(client, case_id)
    assert done["case"]["state"] == "waiting_for_approval" and "paused" not in done["extra"]
    events = client.get(f"/api/cases/{case_id}/stream").text
    assert "event: resumed" in events and "event: case_state" in events  # the live trace says the case was continued


def test_the_demo_explanation_reads_right_for_any_label_and_says_why_options_were_left_out(client):
    """A bonus bigger than the savings: both prepay options are ruled out, so "no prepayment" is the only choice. The demo model used to write
    "My proposal is to no prepayment" and never said where the other options went."""
    assert client.post("/api/facts/investment-return", json={"borrower_id": "B0004", "annual_return_pct": "7", "return_basis": "after tax"}).status_code == 200
    case_id = start(client, {"event_type": "bonus", "borrower_id": "B0004", "loan_id": "LN00004", "detail": {"amount": "1500000"}})
    body = settle(client, case_id)
    proposal = body["case"]["proposal"]
    assert body["case"]["state"] == "waiting_for_approval" and proposal["numbers_verified"] is True
    text = proposal["explanation"]
    assert text.startswith("My proposal: no prepayment.") and "is to no" not in text
    for left_out in ("prepay, keep the EMI, finish sooner", "prepay, keep the tenure, lower EMI"):
        assert f"I left out {left_out}: the engine marks it not affordable (The amount is more than the liquid savings of ₹4,50,000)." in text


# ================================================================ a slow database (found live on Expo day: the host restarted the server)
def test_health_answers_at_once_with_the_last_figures_when_the_database_is_busy(app, client):
    before = client.get("/api/health").json()
    store = app.state.store
    held, release = threading.Event(), threading.Event()

    def hold():
        with store._lock:  # someone else is using the one connection
            held.set()
            release.wait(20)

    t = threading.Thread(target=hold)
    t.start()
    held.wait(5)
    try:
        began = time.monotonic()
        during = client.get("/api/health")
        took = time.monotonic() - began
    finally:
        release.set()
        t.join()
    assert during.status_code == 200 and during.json()["cases"] == before["cases"]
    assert took < 4, "the host counts a health check of 5 seconds as a dead server"


def test_health_counts_the_cases_by_state_and_is_up_to_date_when_the_database_is_not_busy(client):
    assert client.get("/api/health").json()["cases"]["waiting_for_approval"] == 0
    case = start(client, {"event_type": "new_offer", "borrower_id": "B0002", "loan_id": "LN00002", "detail": {}})
    case_id = case["case_id"] if isinstance(case, dict) else case
    settle(client, case_id)
    assert client.get("/api/health").json()["cases"]["waiting_for_approval"] == 1
