"""Document Reader ticket 06: the confirmation screen's backend, end to end."""

import pytest
from fastapi.testclient import TestClient

from loanpilot.webapp import app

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
