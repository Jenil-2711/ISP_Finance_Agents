"""Document Reader ticket 06: the confirmation screen's backend, end to end."""

import pytest
from fastapi.testclient import TestClient

from loanpilot.agents.document_reader.webapp import app

client = TestClient(app)


def test_a_clean_sample_letter_is_ready_to_confirm_and_says_demo_reader():
    d = client.post("/api/read-sample/SL0001").json()
    assert d["state"] == "settled" and d["can_confirm"] and "demo reader" in d["mode"]
    assert len(d["fields"]) == 16 and all(f["citation"] for f in d["fields"])
    assert "Sparrow Small Finance Bank" in d["letter"]


def test_a_missing_field_blocks_confirm_until_the_borrower_fills_it():
    d = client.post("/api/demo/missing").json()
    assert d["state"] == "needs_you" and "Part-prepayment charge" in d["open"] and "need these from you" in d["ask"]
    assert client.post(f"/api/{d['session']}/confirm").status_code == 409
    r = client.post(f"/api/{d['session']}/carry-on").json()
    assert r["refused"] and "false and misleading" in r["explanation"]
    d = client.post(f"/api/{d['session']}/edit", json={"key": "part_prepayment_charge", "value": "0", "reason": "from my statement"}).json()
    assert d["state"] == "settled"
    d = client.post(f"/api/{d['session']}/confirm").json()
    assert d["state"] == "confirmed" and d["confirmed"]["changes"] == 1


def test_uncertain_fields_need_a_check_and_cancel_discards():
    d = client.post("/api/demo/unclear").json()
    assert {"Rate reset", "Lock-in"} <= set(d["open"])
    for k in ("lock_in", "reset"):
        d = client.post(f"/api/{d['session']}/check", json={"key": k}).json()
    assert d["can_confirm"]
    d = client.post(f"/api/{d['session']}/cancel").json()
    assert d["state"] == "cancelled" and client.post(f"/api/{d['session']}/confirm").status_code == 409


@pytest.mark.parametrize("kind,word", [("two-loans", "more than one loan"), ("hidden-instruction", "blocked"), ("not-a-loan", "does not look like a loan")])
def test_hard_cases_hand_over_with_a_plain_reason(kind, word):
    d = client.post(f"/api/demo/{kind}").json()
    assert word in d["handover"]["reason"] and "session" not in d


def test_the_page_loads():
    html = client.get("/").text
    assert "Confirm your loan details" in html and "Confirm these details" in html


def test_a_pdf_upload_works():
    from loanpilot.dataset.letters import LETTERS
    d = client.post("/api/read", content=(LETTERS / "SL0003.pdf").read_bytes()).json()
    assert d["can_confirm"]
    bad = client.post("/api/read", content=b"not a pdf").json()
    assert "could not be read" in bad["handover"]["reason"]


# ---------------------------------------------------------------- review findings (15 Dec 2026)
def _settled():
    return client.post("/api/read-sample/SL0001").json()


@pytest.mark.parametrize("value", ["NaN", "Infinity", "-Infinity", "sNaN"])
def test_a_non_finite_amount_is_never_accepted_or_confirmable(value):
    s = _settled()["session"]
    d = client.post(f"/api/{s}/edit", json={"key": "amount", "value": value}).json()
    assert d["state"] == "needs_you" and not d["can_confirm"]
    assert client.post(f"/api/{s}/confirm").status_code == 409


def test_a_bad_processing_fee_blocks_confirm():
    s = _settled()["session"]
    for bad in ("abc", "-5000"):
        d = client.post(f"/api/{s}/edit", json={"key": "processing_fee", "value": bad}).json()
        assert not d["can_confirm"] and [f for f in d["fields"] if f["key"] == "processing_fee"][0]["problem"]


def test_illegal_actions_are_4xx_never_500():
    s = _settled()["session"]
    assert client.post(f"/api/{s}/edit", json={"key": "nope", "value": "1"}).status_code == 422
    assert client.post(f"/api/{s}/edit", json={"value": "1"}).status_code == 422
    assert client.post(f"/api/{s}/edit", json={"key": "tenure", "value": 5}).status_code == 422
    assert client.post(f"/api/{s}/check", json={"key": "tenure"}).status_code == 422
    assert client.post(f"/api/{s}/confirm").status_code == 200
    assert client.post(f"/api/{s}/cancel").status_code == 409  # a confirmed loan cannot be cancelled
    assert client.post(f"/api/{s}/edit", json={"key": "tenure", "value": "100"}).status_code == 409


def test_the_ask_text_follows_the_borrowers_answers_not_the_first_draft():
    d = client.post("/api/demo/missing").json()
    s = d["session"]
    d = client.post(f"/api/{s}/edit", json={"key": "part_prepayment_charge", "value": "0"}).json()
    assert d["state"] == "settled" and d["ask"] == ""
    d = client.post(f"/api/{s}/edit", json={"key": "tenure", "value": "9999"}).json()
    assert not d["can_confirm"] and "Tenure" in d["ask"] and "Nothing is missing" not in d["ask"]
    r = client.post(f"/api/{s}/carry-on").json()
    assert r["refused"] and "Tenure" in r["explanation"]


def test_html_in_a_letter_value_is_escaped_by_the_page():
    html = client.get("/").text
    assert "esc(String(f.value" in html and "${f.value}" not in html  # every value goes through esc()
    assert '&quot;' in html  # esc() also escapes quotes


def test_a_failed_upload_never_leaves_a_stale_session_on_screen():
    html = client.get("/").text
    assert "S=null;handover(" in html and "$('file').value=''" in html


def test_the_daily_cost_cap_carries_across_reads():
    from decimal import Decimal
    from loanpilot.agents.document_reader import webapp
    before = webapp.DAY["spent"]
    client.post("/api/read-sample/SL0004")
    assert webapp.DAY["spent"] > before
