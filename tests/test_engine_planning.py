"""Tests for the group B planning skills (skills/README.md): 07, 08, 09, 10, 11, 12, 13."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal as D

import pytest

from loanpilot.dataset.config import AS_OF
from loanpilot.dataset.io import DATA_V1, contract_from_row, load_rate_source, prepayments_by_loan, read_csv
from loanpilot.engine import (
    FLAGGED,
    PlanningRates,
    affordability,
    compare_offers,
    constant_rate_schedule,
    max_principal,
    processing_fee,
    schedule,
    tenure_for_emi,
    total_cost,
)
from loanpilot.dates import add_months
from loanpilot.loan_math import emi
from loanpilot.profile import build_profile
from loanpilot.simulation import MAX_TENURE_MONTHS, simulate


@pytest.fixture(scope="module")
def t():
    names = ["loans", "borrowers", "loan_offers", "lenders", "pricing_adjustments", "life_events"]
    return {n: read_csv(DATA_V1 / f"{n}.csv") for n in names}


@pytest.fixture(scope="module")
def rates():
    return load_rate_source()


@pytest.fixture(scope="module")
def prepay(t):
    return prepayments_by_loan(t["life_events"])


def loan(t, loan_id):
    return next(r for r in t["loans"] if r["loan_id"] == loan_id)


def borrower(t, borrower_id):
    return next(b for b in t["borrowers"] if b["borrower_id"] == borrower_id)


# ---------------------------------------------------------------- 08 calculate-emi
@pytest.mark.parametrize(
    "principal, rate, months, expected",
    [
        ("5500000", "7.40", 300, "40287.44"),  # DC01 at sanction
        ("3500000", "6.95", 180, "31361.24"),  # DC05 at sanction
        ("120000", "0", 12, "10000.00"),  # zero interest
        ("100000", "0", 3, "33333.34"),  # zero interest, rounded up
    ],
)
def test_emi_known_values(principal, rate, months, expected):
    assert emi(D(principal), D(rate), months) == D(expected)


# ---------------------------------------------------------------- 09 build-amortisation-schedule
def test_schedule_matches_simulation_for_every_loan(t, rates, prepay):
    for row in t["loans"]:
        c = contract_from_row(row)
        p = prepay.get(row["loan_id"], [])
        s = schedule(c, rates, p, until=AS_OF)
        sim = simulate(c, rates, p, AS_OF)
        assert (s.emi, s.outstanding_principal, s.remaining_tenure_months, s.emis_paid) == (
            sim.emi, sim.outstanding_principal, sim.remaining_tenure_months, sim.emis_paid,
        ), row["loan_id"]


def test_schedule_matches_stored_values_for_every_loan(t, rates, prepay):
    for row in t["loans"]:
        s = schedule(contract_from_row(row), rates, prepay.get(row["loan_id"], []), until=AS_OF)
        assert s.emi == D(row["emi_inr"]), row["loan_id"]
        assert s.outstanding_principal == D(row["outstanding_principal_inr"]), row["loan_id"]
        assert s.remaining_tenure_months == int(row["remaining_tenure_months"]), row["loan_id"]


def test_full_schedules_end_at_zero_and_add_up(t, rates, prepay):
    future = PlanningRates(rates, AS_OF)
    for row in t["loans"]:
        s = schedule(contract_from_row(row), future, prepay.get(row["loan_id"], []))
        assert s.outstanding_principal == 0 and s.rows[-1].closing_balance == 0, row["loan_id"]
        assert len(s.rows) <= MAX_TENURE_MONTHS[row["loan_type"]], row["loan_id"]
        # Every rupee paid is either the opening balance or interest.
        assert s.total_payments + s.total_prepayments == s.opening_balance + s.total_interest, row["loan_id"]
        for r in s.rows:
            assert r.principal == r.payment - r.interest
            assert r.closing_balance == r.opening_balance + r.interest - r.payment


def test_schedule_rows_follow_each_other(t, rates, prepay):
    row = loan(t, "LN00001")
    s = schedule(contract_from_row(row), PlanningRates(rates, AS_OF))
    for before, after in zip(s.rows, s.rows[1:]):
        start = before.balance_after_prepayment if before.prepayment else before.closing_balance
        assert after.opening_balance == start
        assert after.month == before.month + 1


def test_dc01_emi_was_raised_by_the_minimum_emi_rule(t, rates):
    s = schedule(contract_from_row(loan(t, "LN00001")), rates, until=AS_OF)
    assert s.rows[0].emi == D("40287.44")
    assert any(r.emi_raised for r in s.rows)
    assert s.emi == D("47245.46")
    assert s.outstanding_principal == D("5107583.98")


def test_dc05_tenure_stretched(t, rates):
    s = schedule(contract_from_row(loan(t, "LN00005")), rates, until=AS_OF)
    assert s.emi == D("31361.24")
    assert s.emis_paid == 61
    assert s.remaining_tenure_months == 162
    assert s.emis_paid + s.remaining_tenure_months == 223


def test_education_moratorium_is_added_to_the_opening_balance(t, rates):
    rows = [r for r in t["loans"] if int(r["moratorium_months"] or 0) > 0]
    assert rows, "dataset v1 should contain education loans with a moratorium"
    for row in rows:
        s = schedule(contract_from_row(row), rates, until=AS_OF)
        assert s.moratorium_interest > 0
        assert s.opening_balance == D(row["sanctioned_amount_inr"]) + s.moratorium_interest


def test_constant_rate_schedule_takes_exactly_the_tenure():
    for p, r, n in [("500000", "10.5", 60), ("2500000", "8.75", 240), ("90000", "0", 9)]:
        s = constant_rate_schedule(D(p), D(r), n, date(2027, 1, 5))
        assert len(s.rows) == n
        assert s.rows[-1].closing_balance == 0
        assert s.rows[-1].payment <= s.emi


# ---------------------------------------------------------------- 10 calculate-total-cost
@pytest.mark.parametrize(
    "amount, pct, fee_min, fee_max, expected",
    [
        ("1000000", "0.50", "2000", "15000", "5000.00"),  # in range
        ("100000", "0.50", "2000", "15000", "2000.00"),  # raised to the minimum
        ("9000000", "0.50", "2000", "15000", "15000.00"),  # cut to the maximum
        ("9000000", "0.50", "2000", None, "45000.00"),  # no cap
        ("333333", "1.25", "0", None, "4166.66"),  # 4166.6625 rounds to the paisa
    ],
)
def test_processing_fee(amount, pct, fee_min, fee_max, expected):
    got = processing_fee(D(amount), D(pct), D(fee_min), D(fee_max) if fee_max else None)
    assert got == D(expected)


def test_total_cost_adds_fees_and_interest():
    s = constant_rate_schedule(D("1000000"), D("9"), 120, date(2027, 1, 5))
    c = total_cost(D("1000000"), s, D("5000"), D("10000"))
    assert c.total_paid == s.total_payments
    assert c.total_interest == s.total_payments - D("1000000")
    assert c.total_interest == s.total_interest
    assert c.gst == D("900.00")  # 18% GST on the Rs 5,000 fee (D-026)
    assert c.total_cost == c.total_paid + D("5000") + D("900.00") + D("10000")
    assert c.gst_included is True


def test_total_cost_refuses_an_unfinished_schedule(t, rates):
    s = schedule(contract_from_row(loan(t, "LN00001")), rates, until=AS_OF)
    with pytest.raises(ValueError):
        total_cost(D("5500000"), s)


# ---------------------------------------------------------------- 11 solve-tenure-or-amount
@pytest.mark.parametrize("p, r, n", [("5500000", "7.40", 300), ("800000", "16.80", 48), ("250000", "11", 36), ("60000", "0", 12)])
def test_tenure_for_emi_inverts_emi(p, r, n):
    assert tenure_for_emi(D(p), D(r), emi(D(p), D(r), n)) == n


def test_tenure_for_emi_dc05(t, rates):
    c = contract_from_row(loan(t, "LN00005"))
    s = schedule(c, rates, until=AS_OF)
    next_rate = rates.loan_rate_on(c.terms, add_months(c.first_emi_date, s.emis_paid - 1))
    assert tenure_for_emi(s.outstanding_principal, next_rate, s.emi) == s.remaining_tenure_months


def test_tenure_for_emi_refuses_an_emi_below_interest():
    with pytest.raises(ValueError, match="never end"):
        tenure_for_emi(D("1000000"), D("12"), D("10000"))  # interest alone is 10,000


def test_tenure_for_emi_refuses_above_the_maximum():
    with pytest.raises(ValueError, match="maximum"):
        tenure_for_emi(D("1000000"), D("10"), D("15000"), loan_type="car")


@pytest.mark.parametrize("budget, r, n", [("40287.44", "7.40", 300), ("25000", "10.5", 60), ("10000", "0", 12), ("1.00", "9", 12)])
def test_max_principal_is_the_largest_that_fits(budget, r, n):
    p = max_principal(D(budget), D(r), n)
    assert emi(p, D(r), n) <= D(budget)
    assert emi(p + 1, D(r), n) > D(budget)


def test_max_principal_recovers_dc01():
    assert max_principal(D("40287.44"), D("7.40"), 300) >= D("5500000")


# ---------------------------------------------------------------- 07 build-borrower-profile
def test_dc07_profile(t):
    p = build_profile(borrower(t, "B0007"), t["loans"])
    assert [l.loan_id for l in p.loans] == ["LN00007", "LN00008", "LN00009"]
    assert p.monthly_net_income == D("260000") and p.monthly_expenses == D("90000")
    assert p.total_emi == sum(D(loan(t, i)["emi_inr"]) for i in ["LN00007", "LN00008", "LN00009"])
    assert p.spare_money == D("260000") - D("90000") - p.total_emi


def test_profile_income_override_and_zero_income(t):
    b = borrower(t, "B0004")
    assert build_profile(b, t["loans"], income_override=D("50000")).monthly_net_income == D("50000")
    with pytest.raises(ValueError):
        build_profile(b, t["loans"], income_override=D("0"))


# ---------------------------------------------------------------- 12 check-affordability
def test_d021_stretched_borrowers_are_flagged(t):
    over_60 = []
    for b in t["borrowers"]:
        p = build_profile(b, t["loans"])
        if p.emi_share_pct > 60:
            over_60.append(b["borrower_id"])
            assert affordability(p).status in FLAGGED
    assert len(over_60) == 9  # decision D-021


def test_affordability_levels(t):
    p = build_profile(borrower(t, "B0007"), t["loans"])
    assert affordability(p).status == "ok"
    big = affordability(p, new_emi=D("60000"))  # share above 50%, money still left
    assert big.status == "stretched" and big.spare_money >= 0
    assert affordability(p, new_emi=D("200000")).status == "not affordable"


def test_affordability_replacing_a_loan(t):
    p = build_profile(borrower(t, "B0007"), t["loans"])
    old = D(loan(t, "LN00009")["emi_inr"])
    a = affordability(p, new_emi=old - D("1000"), replaces_loan_id="LN00009")
    assert a.total_emi == p.total_emi - D("1000")
    with pytest.raises(ValueError):
        affordability(p, replaces_loan_id="LN99999")


# ---------------------------------------------------------------- 13 compare-loan-offers
@pytest.fixture(scope="module")
def offer_args(t, rates):
    return dict(
        offers=t["loan_offers"],
        lender_types={l["lender_id"]: l["lender_type"] for l in t["lenders"]},
        premiums={(p["lender_type"], p["credit_score_band"]): D(p["premium_pct"]) for p in t["pricing_adjustments"]},
        rates=rates,
    )


def test_offers_are_ranked_by_total_cost(t, offer_args):
    c = compare_offers(amount=D("4259639.18"), months=218, loan_type="home", balance_transfer=True, credit_score=745,
                       on=AS_OF, first_emi=date(2027, 1, 5), **offer_args)
    costs = [r.total_cost for r in c.ranked]
    assert costs == sorted(costs)
    assert all(r.rate_pct >= r.premium_pct for r in c.ranked)
    assert any(r.is_teaser for r in c.ranked)


def test_offers_eligibility_filters(t, offer_args):
    c = compare_offers(amount=D("1000000"), months=360, loan_type="home", balance_transfer=True, credit_score=600,
                       on=AS_OF, first_emi=date(2027, 1, 5), **offer_args)
    assert c.ranked == ()  # every balance-transfer offer needs at least 675
    reasons = {reason for _, reason in c.dropped}
    assert any("credit score" in r for r in reasons)


def test_offers_drop_expired_offers(t, offer_args):
    # OF0205, OF0208 and OF0210 are personal balance-transfer offers that expired on 30 November 2026.
    c = compare_offers(amount=D("300000"), months=36, loan_type="personal", balance_transfer=True, credit_score=800,
                       on=AS_OF, first_emi=date(2027, 1, 5), **offer_args)
    expired = {oid for oid, reason in c.dropped if "not valid" in reason}
    assert expired == {"OF0205", "OF0208", "OF0210"}
    assert not expired & {r.offer_id for r in c.ranked}
    assert c.ranked  # the open personal balance-transfer offers remain


def test_offers_drop_too_long_tenure(t, offer_args):
    c = compare_offers(amount=D("500000"), months=84, loan_type="personal", balance_transfer=False, credit_score=800,
                       on=AS_OF, first_emi=date(2027, 1, 5), **offer_args)
    assert c.ranked == ()
    assert all("maximum tenure" in r or "not valid" in r for _, r in c.dropped)


# Review finding L1: percentages round half-up, like every other figure in LoanPilot.
def test_emi_share_rounds_half_up(t):
    p = build_profile(borrower(t, "B0007"), t["loans"], income_override=D("8000000"))
    exact = p.total_emi * 100 / D("8000000")
    assert p.emi_share_pct == exact.quantize(D("0.01"), rounding=ROUND_HALF_UP)
    half = build_profile(borrower(t, "B0007"), [], income_override=D("200000"))
    assert affordability(half, new_emi=D("25")).emi_share_pct == D("0.01")  # 0.0125% -> 0.01; 0.005 cases go up
    assert affordability(half, new_emi=D("10")).emi_share_pct == D("0.01")  # 0.005% -> 0.01 (half-even would give 0.00)


# Review finding L3: negative amounts are refused; no loan means no fee.
def test_negative_and_zero_amounts():
    with pytest.raises(ValueError):
        constant_rate_schedule(D("-1000"), D("9"), 12, date(2027, 1, 5))
    s = constant_rate_schedule(D("1000"), D("9"), 12, date(2027, 1, 5))
    with pytest.raises(ValueError):
        total_cost(D("-1000"), s)
    assert processing_fee(D("0"), D("0.5"), D("2000"), D("15000")) == D("0")
