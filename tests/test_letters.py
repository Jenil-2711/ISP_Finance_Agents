"""Document Reader ticket 01: dataset v1.1 sample sanction letters."""

import hashlib
from decimal import Decimal

import pypdf
import pytest

from loanpilot.dataset.io import DATA_V1, read_csv
from loanpilot.dataset.letters import DATA_V1_1, LETTERS, generate, indian, letter_lines, person


@pytest.fixture(scope="module")
def loans():
    return [l for l in read_csv(DATA_V1 / "loans.csv") if l["sanction_letter_id"]]


@pytest.fixture(scope="module")
def lenders():
    return {l["lender_id"]: l["lender_name"] for l in read_csv(DATA_V1 / "lenders.csv")}


def text(path):
    return "\n".join(p.extract_text() for p in pypdf.PdfReader(path).pages)


def test_one_letter_per_loan_with_a_letter_id(loans):
    assert len(loans) == 60
    assert sorted(p.name for p in LETTERS.glob("*.pdf")) == sorted(f"{l['sanction_letter_id']}.pdf" for l in loans)


def test_indian_grouping():
    assert indian(Decimal("5500000")) == "55,00,000"
    assert indian(Decimal("100000")) == "1,00,000"
    assert indian(Decimal("12345678")) == "1,23,45,678"
    assert indian(Decimal("999")) == "999"
    assert indian(Decimal("4200.50")) == "4,200.50"


def test_every_letter_states_every_loan_detail(loans, lenders):
    for loan in loans:
        t = text(LETTERS / f"{loan['sanction_letter_id']}.pdf")
        assert lenders[loan["lender_id"]] in t
        assert f"Rs. {indian(Decimal(loan['sanctioned_amount_inr']))}" in t
        assert f"Tenure: {loan['original_tenure_months']} months" in t
        assert "Date of sanction:" in t and "First EMI is due on" in t
        assert "Processing fee: Rs." in t
        if loan["rate_type"] == "floating":
            assert f"+ {Decimal(loan['spread_pct']):.2f}% per annum" in t
            assert f"reset every {loan['reset_frequency_months']} months" in t
        else:
            assert f"fixed at {Decimal(loan['fixed_rate_pct']):.2f}% per annum" in t
        assert ("Part-prepayment charge:" in t) == (Decimal(loan["part_prepayment_charge_pct"]) > 0)
        assert ("Foreclosure charge:" in t) == (Decimal(loan["foreclosure_charge_pct"]) > 0)
        assert ("Lock-in period:" in t) == (int(loan["lock_in_months"]) > 0)


def test_letters_hold_made_up_personal_data_for_the_masker(loans):
    t = text(LETTERS / "SL0001.pdf")
    name, pan, account = person("B0001")
    assert name in t and pan in t and account in t and "SPECIMEN" in t


def test_checksums_match_and_regeneration_is_identical(tmp_path):
    listed = dict(line.split("  letters/") [::-1] for line in (DATA_V1_1 / "SHA256SUMS").read_text().splitlines())
    assert len(listed) == 60
    for name, digest in listed.items():
        assert hashlib.sha256((LETTERS / name).read_bytes()).hexdigest() == digest
    fresh = generate(tmp_path)  # a fresh run gives the same bytes
    for p in fresh:
        assert p.read_bytes() == (LETTERS / p.name).read_bytes()


def test_dataset_v1_is_untouched():
    for line in (DATA_V1 / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ")
        assert hashlib.sha256((DATA_V1 / name).read_bytes()).hexdigest() == digest
