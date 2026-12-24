"""A signed-in person's confirmed letter becomes a loan in their own portfolio (D-085): seen by them alone, on the engine's own figures, nothing assumed."""

import time
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from loanpilot.backend.app import create_app
from loanpilot.dataset.letters import LETTERS
from loanpilot.service import LoanPilotService

ABOUT = {"monthly_income": "1,20,000", "monthly_expenses": 40000, "savings": "200000", "credit_score": 780, "employment_type": "salaried", "paid_on_time": True}


class Login:
    """What the hosted backend's sign-in check does (3d-website/host_api.py): the account comes with the request."""

    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            user = dict(scope["headers"]).get(b"x-test-user", b"").decode()
            scope = {**scope, "state": {**(scope.get("state") or {}), **({"user_id": user} if user else {})}}
        await self.inner(scope, receive, send)


def site(folder):
    app = create_app(data_dir=folder, mode="demo", news_loop=False)
    app.add_middleware(Login)
    return app


@pytest.fixture()
def app(tmp_path):
    return site(tmp_path)


def who(app, user=None):
    return TestClient(app, headers={"X-Test-User": user} if user else {})


def confirmed(c, sample="SL0005", changes=None, **query):
    read = c.post(f"/api/read-sample/{sample}").json()
    s = read["session"]
    for key, value in (changes or {}).items():
        assert c.post(f"/api/{s}/edit", json={"key": key, "value": value}).status_code == 200
    done = c.post(f"/api/{s}/confirm", params=query)
    assert done.status_code == 200, done.text
    return s


def add(c, letter, **changes):
    return c.post("/api/me/loans", json={"letter_id": letter, **ABOUT, **changes})


def settle(c, case_id):
    for _ in range(200):
        d = c.get(f"/api/cases/{case_id}").json()
        if not d["running"] and d["case"]["state"] not in ("new", "analysing"):
            return d
        time.sleep(0.05)
    raise AssertionError("the case did not settle")


def test_a_new_account_is_empty(app):
    assert who(app, "asha").get("/api/me").json() == {"signed_in": True, "cases": [], "letters": [], "borrower_id": None, "about": None, "loans": []}


def test_a_confirmed_letter_becomes_a_loan_on_every_screen_with_the_engines_figures(app):
    c = who(app, "asha")
    r = add(c, confirmed(c, "SL0005"))
    assert r.status_code == 201, r.text
    b, l = r.json()["borrower_id"], r.json()["loan_id"]
    assert (b, l) == ("B9001", "LN90001")
    page = c.get(f"/api/borrowers/{b}").json()
    assert Decimal(page["borrower"]["monthly_net_income"]) == 120000 and [x["loan_id"] for x in page["loans"]] == [l] and page["cases"] == []
    mine, theirs = c.get(f"/api/loans/{l}").json(), c.get("/api/loans/LN00005").json()  # SL0005 is LN00005's own letter
    assert mine["loan"]["status"] == theirs["loan"]["status"] and mine["lender_name"] == "Peacock Bank"
    assert c.get(f"/api/loans/{l}/charts").json()["balance"] == c.get("/api/loans/LN00005/charts").json()["balance"]
    assert c.get(f"/api/rules/{l}").status_code == 200 and c.get(f"/api/loans/{l}/charts/scenarios").status_code == 200
    me = c.get("/api/me").json()
    assert me["borrower_id"] == b and me["loans"][0]["loan_id"] == l and me["letters"][0]["loan_id"] == l


@pytest.mark.parametrize("event", [
    {"event_type": "new_offer", "detail": {"offer_id": "any"}},
    {"event_type": "rate_change", "detail": {"effective_date": "2026-12-04"}},
    {"event_type": "bonus", "detail": {"amount": "100000"}},
    {"event_type": "income_change", "detail": {"new_monthly_income": "90000"}},
])
def test_the_agents_work_on_the_persons_own_loan_up_to_their_approval(app, event):
    c = who(app, "asha")
    ids = add(c, confirmed(c)).json()
    if event["event_type"] == "bonus":
        assert c.post("/api/facts/investment-return", json={"borrower_id": ids["borrower_id"], "annual_return_pct": 7, "return_basis": "after tax"}).status_code == 200
    r = c.post("/api/events", json={**event, **ids})
    assert r.status_code == 202, r.text
    d = settle(c, r.json()["case_id"])
    assert d["case"]["state"] == "waiting_for_approval", d["case"]["history"][-1]
    assert c.post(f"/api/cases/{d['case']['case_id']}/decision", json={"outcome": "approve"}).status_code == 200


def test_nobody_else_can_see_or_use_a_persons_loan_or_case(app):
    a = who(app, "asha")
    ids = add(a, confirmed(a)).json()
    b, l = ids["borrower_id"], ids["loan_id"]
    case = a.post("/api/events", json={"event_type": "new_offer", "detail": {}, **ids}).json()["case_id"]
    key = settle(a, case)["stream_key"]
    for other in (who(app, "ravi"), who(app)):
        for path in (f"/api/borrowers/{b}", f"/api/loans/{l}", f"/api/loans/{l}/charts", f"/api/loans/{l}/charts/scenarios", f"/api/loans/{l}/charts/refinance/OF0001",
                     f"/api/rules/{l}", f"/api/cases/{case}", f"/api/cases/{case}/stream", f"/api/cases/{case}/stream?key=wrong"):
            got = other.get(path)
            assert got.status_code == 404, path
            assert "there is no" in got.json()["detail"]  # the same words as for an ID that was never used
        assert other.post("/api/events", json={"event_type": "new_offer", "detail": {}, **ids}).status_code == 404
        assert other.post(f"/api/cases/{case}/decision", json={"outcome": "approve"}).status_code == 404
        assert other.post(f"/api/cases/{case}/resume").status_code == 404
        assert other.post("/api/facts/conversion-fee", json={"loan_id": l, "fee": 1}).status_code == 404
        assert other.post("/api/facts/investment-return", json={"borrower_id": b, "annual_return_pct": 7, "return_basis": "after tax"}).status_code == 404
        assert case not in [x["case_id"] for x in other.get("/api/cases").json()["cases"]]
        assert other.get("/api/borrowers?limit=200").json()["total"] == 1000
    assert "event: end" in who(app).get(f"/api/cases/{case}/stream?key={key}").text  # the owner's page has the key: a browser's stream carries no login
    assert case in [x["case_id"] for x in a.get("/api/cases").json()["cases"]]


def test_the_shared_data_never_changes(app):
    before = LoanPilotService()
    c = who(app, "asha")
    add(c, confirmed(c))
    assert app.state.svc.t == before.t and app.state.svc.loans == before.loans and app.state.svc.lender_type == before.lender_type


def test_two_loans_two_people_and_a_restart(app, tmp_path):
    a, r = who(app, "asha"), who(app, "ravi")
    first = confirmed(a, "SL0001")
    one = add(a, first).json()
    assert add(a, first).json() == one  # the same letter again is the same loan
    two = add(a, confirmed(a, "SL0003")).json()
    his = add(r, confirmed(r)).json()
    assert two["borrower_id"] == one["borrower_id"] == "B9001" and his["borrower_id"] == "B9002" and len({one["loan_id"], two["loan_id"], his["loan_id"]}) == 3
    a.post("/api/facts/investment-return", json={"borrower_id": "B9001", "annual_return_pct": 7, "return_basis": "after tax"})
    app.state.store.close()
    again = site(tmp_path)
    assert [x["loan_id"] for x in who(again, "asha").get("/api/borrowers/B9001").json()["loans"]] == [one["loan_id"], two["loan_id"]]
    assert who(again, "ravi").get("/api/borrowers/B9001").status_code == 404


@pytest.mark.parametrize("changes, says", [
    ({"monthly_income": ""}, "income"), ({"monthly_income": 0}, "above zero"), ({"monthly_expenses": "lots"}, "expenses"), ({"savings": -1}, "savings"),
    ({"credit_score": ""}, "credit score"), ({"credit_score": 1200}, "300 to 900"), ({"employment_type": "pirate"}, "salaried"), ({"paid_on_time": False}, "guessing"),
])
def test_nothing_the_letter_does_not_say_is_assumed(app, changes, says):
    c = who(app, "asha")
    r = add(c, confirmed(c), **changes)
    assert r.status_code == 422 and says in r.json()["detail"]
    assert c.get("/api/me").json()["loans"] == []


def test_a_lender_we_do_not_know(app):
    c = who(app, "asha")
    letter = confirmed(c, "SL0001", {"lender": "Bank of Somewhere"})
    assert c.get("/api/me").json()["letters"][0]["lender_known"] is False
    assert "what kind of lender" in add(c, letter).json()["detail"]
    r = add(c, letter, lender_type="public_bank")
    assert r.status_code == 201, r.text
    d = c.get(f"/api/loans/{r.json()['loan_id']}").json()
    assert d["lender_name"] == "Bank of Somewhere" and d["loan"]["lender_type"] == "public_bank"


OWN_RATE = {"lender": "Meridian Demo Bank", "benchmark": "lender_reference_rate", "rate": "0.50", "reset": "3"}
NEW = {**OWN_RATE, "sanction_date": "2026-12-19", "first_emi_date": "2027-02-05"}  # found on Expo day: a letter from last week on the bank's own rate


def test_a_new_loan_on_an_unknown_lenders_own_rate_needs_only_the_rate_paid_today(app, tmp_path):
    c = who(app, "asha")
    letter = confirmed(c, "SL0001", NEW)
    assert c.get("/api/me").json()["letters"][0]["asks_rate"] == {"rate": True, "unchanged": False}
    assert "interest rate you pay today" in add(c, letter, lender_type="public_bank").json()["detail"]
    for wrong in ("lots", 0, 99, "0.25", "NaN"):
        assert add(c, letter, lender_type="public_bank", rate_today=wrong).status_code == 422
    r = add(c, letter, lender_type="public_bank", rate_today="8.75%")
    assert r.status_code == 201, r.text
    d = c.get(f"/api/loans/{r.json()['loan_id']}").json()
    assert Decimal(d["loan"]["status"]["rate_now_pct"]) == Decimal("8.75") and Decimal(d["loan"]["status"]["balance"]) == 5500000
    n = c.get("/api/me").json()["loans"][0]
    assert Decimal(n["rate_now_pct"]) == Decimal("8.75") and n["breaches"] == 1  # R6: a bank's new loan must use an outside benchmark
    app.state.store.close()
    assert Decimal(who(site(tmp_path), "asha").get(f"/api/loans/{r.json()['loan_id']}").json()["loan"]["status"]["rate_now_pct"]) == Decimal("8.75")


@pytest.mark.parametrize("event", [{"event_type": "new_offer", "detail": {}}, {"event_type": "rate_change", "detail": {"effective_date": "2026-12-04"}},
                                   {"event_type": "bonus", "detail": {"amount": "100000"}}, {"event_type": "income_change", "detail": {"new_monthly_income": "90000"}}])
@pytest.mark.parametrize("score", [450, 780])
def test_every_case_runs_on_that_loan_up_to_the_persons_approval(app, event, score):
    c = who(app, "asha")
    ids = add(c, confirmed(c, "SL0001", NEW), lender_type="public_bank", rate_today="8.75", credit_score=score, monthly_income=1000000).json()
    c.post("/api/facts/investment-return", json={"borrower_id": ids["borrower_id"], "annual_return_pct": 7, "return_basis": "after tax"})
    d = settle(c, c.post("/api/events", json={**event, **ids}).json()["case_id"])
    assert d["case"]["state"] == "waiting_for_approval", d["case"]["history"][-1]


def test_after_a_reset_the_rate_must_have_been_the_same_or_nothing_is_added(app):
    c = who(app, "asha")
    letter = confirmed(c, "SL0001", {**OWN_RATE, "sanction_date": "2025-03-10", "first_emi_date": "2025-04-05"})
    assert c.get("/api/me").json()["letters"][0]["asks_rate"] == {"rate": True, "unchanged": True}
    r = add(c, letter, lender_type="nbfc", rate_today="9")
    assert r.status_code == 422 and "guessing" in r.json()["detail"]
    r = add(c, letter, lender_type="nbfc", rate_today="9", rate_unchanged=True)
    assert r.status_code == 201, r.text
    s = c.get(f"/api/loans/{r.json()['loan_id']}").json()["loan"]["status"]
    assert s["emis_paid"] == 21 and Decimal(s["rate_now_pct"]) == 9


def test_a_lender_we_know_is_never_asked_for_its_rate(app):
    c = who(app, "asha")
    confirmed(c, "SL0001")
    assert c.get("/api/me").json()["letters"][0]["asks_rate"] == {"rate": False, "unchanged": False}


def test_only_your_own_confirmed_letter_and_never_one_from_the_demo(app):
    a, r = who(app, "asha"), who(app, "ravi")
    assert add(r, confirmed(a)).status_code == 404
    assert add(who(app), "x").status_code == 401
    confirmed(r, demo="true")
    assert r.get("/api/me").json()["letters"] == []


def test_every_sample_letter_is_added_or_refused_in_plain_words(app):
    added = 0
    for i, path in enumerate(sorted(LETTERS.glob("*.pdf"))):
        c = who(app, f"user-{i}")
        r = add(c, confirmed(c, path.stem))
        assert r.status_code in (201, 422), (path.stem, r.text)
        if r.status_code == 201:
            added += 1
            row = app.state.svc.loan_row(next(x["loan_id"] for x in app.state.svc.t["loans"] if x["sanction_letter_id"] == path.stem))
            if not app.state.svc.prepayments.get(row["loan_id"]):  # a part-prepayment is not in the letter
                assert Decimal(c.get("/api/me").json()["loans"][0]["balance"]) == Decimal(row["outstanding_principal_inr"]), path.stem
    assert added >= 50


def test_a_letter_from_this_month_whose_first_emi_is_still_to_come(app):
    c = who(app, "asha")
    r = add(c, confirmed(c, "SL0001", {"sanction_date": "2026-12-20", "first_emi_date": "2027-02-05"}))
    assert r.status_code == 201, r.text
    d = c.get(f"/api/loans/{r.json()['loan_id']}").json()
    assert d["loan"]["status"]["emis_paid"] == 0 and Decimal(d["loan"]["status"]["balance"]) == 5500000


# ---------------------------------------------------------------- from the letter to the approval, every agent in turn (D-087)
FULL_CHECK = {"event_type": "rate_change", "detail": {"effective_date": "2026-12-04", "full_check": True}}


@pytest.mark.parametrize("sample, changes, extra", [("SL0005", {}, {}), ("SL0003", {}, {}), ("SL0001", NEW, {"lender_type": "public_bank", "rate_today": "8.75"})])
def test_a_full_check_runs_every_agent_in_order_up_to_the_approval(app, sample, changes, extra):
    c = who(app, "asha")
    ids = add(c, confirmed(c, sample, changes), **extra).json()
    assert c.get("/api/me").json()["letters"][0]["reader"]["read"] > 0  # what the Document Reader's own step shows
    d = settle(c, c.post("/api/events", json={**FULL_CHECK, **ids}).json()["case_id"])
    assert d["case"]["state"] == "waiting_for_approval" and d["case"]["detail"]["full_check"] is True
    assert d["extra"]["route"] == ["monitor", "scenario", "planner", "explainer", "number_check", "approval"]


def test_the_monitor_finds_the_very_change_the_case_is_about(app):
    """It used to look from the day after: "No benchmark changed between 2026-12-04 and ..." for the change of 4 December."""
    c = who(app, "asha")
    case = c.post("/api/events", json={"event_type": "rate_change", "borrower_id": "B0005", "loan_id": "LN00005", "detail": {"effective_date": "2026-12-04"}}).json()["case_id"]
    settle(c, case)
    found = next(e for e in app.state.store.trace(case) if e["kind"] == "tool_result" and e["tool"] == "detect_benchmark_changes")
    assert [(x["effective_date"], x["old_pct"], x["new_pct"]) for x in found["result"]["changes"]] == [("2026-12-04", "5.50", "6.00")]
