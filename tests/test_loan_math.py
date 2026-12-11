from datetime import date
from decimal import Decimal as D

import pytest

from loanpilot.credit import credit_score_band
from loanpilot.dates import add_months, months_between
from loanpilot.loan_math import emi, months_to_repay, pay_one_month
from loanpilot.rng import Rng


def test_emi_hand_worked_example():
    # 1,00,000 at 12% a year for 12 months: EMI = 8,884.88
    assert emi(D("100000"), D("12"), 12) == D("8884.88")


def test_emi_zero_rate():
    assert emi(D("120000"), D("0"), 12) == D("10000.00")


def test_emi_repays_within_tenure():
    assert months_to_repay(D("2500000"), D("8.50"), emi(D("2500000"), D("8.50"), 240)) == 240


def test_small_residual_is_cleared():
    # 100.00 + 1.00 interest - 100.50 EMI leaves 0.50, which is below 1 rupee and is cleared.
    interest, payment, balance = pay_one_month(D("100.00"), D("12"), D("100.50"))
    assert interest == D("1.00")
    assert balance == D("0")
    assert payment == D("101.00")


def test_residual_of_one_rupee_or_more_is_kept():
    _, payment, balance = pay_one_month(D("100.50"), D("12"), D("100.00"))
    assert payment == D("100.00")
    assert balance == D("1.51")


def test_months_to_repay_rejects_emi_below_interest():
    with pytest.raises(ValueError):
        months_to_repay(D("1000000"), D("12"), D("10000"))


def test_credit_score_bands():
    assert credit_score_band(800) == "750_and_above"
    assert credit_score_band(750) == "750_and_above"
    assert credit_score_band(749) == "700_749"
    assert credit_score_band(650) == "650_699"
    assert credit_score_band(649) == "below_650"
    with pytest.raises(ValueError):
        credit_score_band(250)


def test_add_months():
    assert add_months(date(2026, 11, 5), 2) == date(2027, 1, 5)
    assert add_months(date(2026, 1, 28), -1) == date(2025, 12, 28)
    assert months_between(date(2016, 4, 1), date(2026, 12, 11)) == 128


def test_rng_is_reproducible():
    a, b = Rng(42), Rng(42)
    assert [a.random() for _ in range(5)] == [b.random() for _ in range(5)]
    # Python guarantees random() for a given integer seed; this pins the first value.
    assert Rng(42).random() == 0.6394267984578837
