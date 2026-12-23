"""A person's own letter, worded and laid out unlike the 60 samples (D-084): whatever is readable is shown, a wrong value is never shown as found,
and what the letter does not plainly say is left for the person."""

from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from loanpilot.agents.document_reader import confirmation, ocr, reader
from loanpilot.agents.document_reader.confirmation import as_written
from loanpilot.agents.document_reader.webapp import app

INTRO = "Lakeview Bank Ltd\nSanction Letter\nDate: 19/12/2026\nDear Sir,\nYour application for a housing loan has been sanctioned on the following terms:\n"
TABLE = INTRO + """Particulars Details
Type of Loan Home Loan
Sanctioned Loan Amount Rs. 45,00,000/- (Rupees Forty Five Lakh only)
Loan Tenure 240 months
Rate of Interest 8.75% p.a. floating (Repo Rate 6.00% + spread 2.75%)
Reset frequency Every 3 months
Processing Fee Rs. 11,250 plus GST
Pre-payment / Foreclosure charges Nil
Lock-in period Nil
EMI Rs. 39,767
Date of first EMI 05/02/2027"""
KFS = """Key Facts Statement
Name of the Regulated Entity: Lakeview Bank Ltd
1 Loan proposal / account no. LV-2026-0091 Type of loan: Home
2 Sanctioned Loan amount (in Rupees) 45,00,000
4 Loan term (year/months/days) 240 months
5 Instalment details Monthly; 240 EPIs of Rs. 39,767 commencing 05/02/2027
6 Interest rate (%) and type (fixed or floating or hybrid) 8.75% floating
7 Reference Benchmark Repo Rate 6.00%, spread 2.75%, reset every 3 months
8 Processing fees One-time Rs. 11,250
9 Annual Percentage Rate (APR) 8.81%
10 Foreclosure charges Nil"""
PROSE = INTRO + ("We have sanctioned a home loan of Rs. 45 lakh, repayable over 20 years in equated monthly instalments. The rate of interest will be 8.75% per annum "
                 "(floating), being the RBI repo rate plus 2.75%. A processing fee of Rs. 11,250 applies.")
RIGHT = {"loan_type": "home", "amount": "4500000", "tenure": "240", "rate_type": "floating", "benchmark": "repo", "rate": "2.75", "reset": "3", "processing_fee": "11250",
         "part_prepayment_charge": "0", "foreclosure_charge": "0", "lock_in": "0", "first_emi_date": "2027-02-05"}


@pytest.fixture
def web():
    return TestClient(app)


def read(web, text):
    d = web.post("/api/read-text", content=text.encode()).json()
    assert "handover" not in d, d
    return d, {f["key"]: f for f in d["fields"]}


@pytest.mark.parametrize("text,at_least", [(TABLE, 12), (KFS, 7), (PROSE, 1)], ids=["bank table", "key facts statement", "sentences"])
def test_a_letter_in_another_banks_words_is_shown_and_nothing_found_is_wrong(web, text, at_least):
    d, f = read(web, text)
    found = {k: x["value"] for k, x in f.items() if x["status"] == "found"}
    assert found == {k: RIGHT[k] for k in found} and len(found) >= at_least
    assert not d["can_confirm"] and d["letter"].startswith(text[:17])
    assert all(x["value"] is None for x in f.values() if x["status"] == "missing")


def test_a_pdf_is_read_the_same_way(web, tmp_path):
    from loanpilot.dataset.letters import write_pdf

    write_pdf(tmp_path / "own.pdf", TABLE.split("\n"))
    d = web.post("/api/read", content=(tmp_path / "own.pdf").read_bytes()).json()
    assert sum(f["status"] == "found" for f in d["fields"]) >= 12


def test_the_person_types_in_the_rest_in_their_own_way_and_only_then_can_confirm(web, monkeypatch):
    d, f = read(web, INTRO + "The loan carries interest and an EMI as per the bank's card. Tenure as discussed.")
    typed = {"loan_type": "Home Loan", "purpose": "Personal", "lender": "Lakeview Bank Ltd", "sanction_date": "19/12/2026", "first_emi_date": "5 Feb 2027", "amount": "Rs. 45,00,000/-",
             "tenure": "240 months", "moratorium": "0", "rate_type": "Floating", "benchmark": "Repo Rate", "rate": "2.75%", "reset": "3 months", "processing_fee": "₹11,250",
             "part_prepayment_charge": "0%", "foreclosure_charge": "0", "lock_in": "0"}
    assert web.post(f"/api/{d['session']}/confirm").status_code == 409
    monkeypatch.setattr(reader, "letter_today", lambda: date(2026, 12, 23))
    monkeypatch.setattr(confirmation, "letter_today", lambda: date(2026, 12, 23))
    d = web.post(f"/api/{d['session']}/edit", json={"key": "amount", "value": "Rs. 45,00,000/-"}).json()
    assert "Loan amount" not in d["ask"] and "Tenure" in d["ask"]  # what is settled is no longer asked for
    for key, value in typed.items():
        d = web.post(f"/api/{d['session']}/edit", json={"key": key, "value": value}).json()
    assert d["can_confirm"], d["ask"]
    assert {x["key"]: x["value"] for x in d["fields"]}["amount"] == "4500000"
    assert web.post(f"/api/{d['session']}/confirm").json()["state"] == "confirmed"


def test_a_rate_that_is_fixed_and_then_floating_is_left_for_the_person(web):
    _, f = read(web, TABLE.replace("8.75% p.a. floating (Repo Rate 6.00% + spread 2.75%)", "8.75% fixed for 3 years, then floating at Repo Rate + 2.75%"))
    assert all(f[k]["status"] != "found" for k in ("rate_type", "rate", "benchmark"))


@pytest.mark.parametrize("key,typed", [("tenure", "20 years"), ("amount", "45 lakh"), ("amount", "45,00,000 or so"), ("first_emi_date", "next month")])
def test_what_a_person_types_is_never_converted_or_guessed(key, typed):
    assert as_written(key, typed) == typed


def test_the_website_knows_whether_photos_can_be_read_here(monkeypatch, web):
    from importlib import util

    monkeypatch.setattr(ocr, "_ENGINE", None)
    monkeypatch.setattr(util, "find_spec", lambda name: None)
    assert ocr.available() is False
    monkeypatch.setattr(util, "find_spec", lambda name: object())
    assert ocr.available() is True


def test_a_letter_from_this_week_is_not_in_the_future_but_one_from_next_week_is():
    from loanpilot.validation import validate_loan

    today = reader.letter_today()
    assert today >= date.today()
    says = lambda d: [p.reason for p in validate_loan({"sanction_date": d.isoformat()}, today) if p.field == "sanction_date"]  # noqa: E731
    assert "is in the future" not in says(today) and "is in the future" in says(today + timedelta(days=7))
