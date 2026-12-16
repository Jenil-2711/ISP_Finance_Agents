"""Plan item 1.3: chart-data functions. The series must agree with the engine's own numbers."""

from decimal import Decimal as D

import pytest

from loanpilot.dataset.io import contract_from_row
from loanpilot.engine import (
    balance_series, break_even, breakeven_curve, emi_vs_tenure, interest_principal_series, schedule,
)
from loanpilot.loan_math import emi
from loanpilot.service import LoanPilotService, NotFound
from loanpilot.store import _plain


@pytest.fixture(scope="module")
def svc():
    return LoanPilotService()


@pytest.fixture(scope="module")
def sched(svc):
    return schedule(contract_from_row(svc.loan_row("LN00001")), svc.rates, svc.prepayments.get("LN00001", []))


def test_balance_series_starts_at_the_opening_balance_and_ends_at_zero(sched):
    s = balance_series(sched)
    assert s[0] == {"month": 0, "due_date": None, "balance": sched.opening_balance, "emi": None, "rate_pct": None}
    assert s[-1]["balance"] == 0 and len(s) == len(sched.rows) + 1
    assert [r["month"] for r in s] == list(range(len(s)))


def test_balance_never_rises(sched):
    balances = [r["balance"] for r in balance_series(sched)]
    assert all(b2 <= b1 for b1, b2 in zip(balances, balances[1:]))


def test_interest_and_principal_add_up_to_the_engines_totals(sched):
    s = interest_principal_series(sched)
    assert s[-1]["cumulative_interest"] == sched.total_interest
    assert s[-1]["cumulative_principal"] == sched.opening_balance
    assert all(r["interest"] + r["principal"] == sched.rows[i].payment for i, r in enumerate(s))


def test_emi_against_tenure_longer_means_smaller_emi_and_more_interest():
    s = emi_vs_tenure(D("1000000"), D("9"), [240, 120, 180, 240, 300])
    assert [r["months"] for r in s] == [120, 180, 240, 300]  # sorted, no duplicates
    assert all(a["emi"] > b["emi"] and a["total_interest"] < b["total_interest"] for a, b in zip(s, s[1:]))
    assert s[2]["emi"] == emi(D("1000000"), D("9"), 240)
    assert s[2]["total_paid"] == s[2]["emi"] * 240


def test_breakeven_curve_agrees_with_the_engines_break_even_month(svc):
    for loan_id in ("LN00001", "LN00002", "LN00006"):
        pos = svc.position(loan_id)
        for rate, cost in ((D("8.00"), D("60000")), (D("7.50"), D("150000")), (D("9.90"), D("10000"))):
            try:
                curve = breakeven_curve(pos, svc.rates, rate, cost)
            except ValueError:
                continue
            be = break_even(pos, svc.rates, rate, cost)
            assert curve["break_even_month"] == be.break_even_month, (loan_id, rate, cost)
            assert curve["series"][-1]["cumulative_saving"] == be.total_saving
            assert curve["series"][0]["monthly_saving"] == be.first_month_saving
            assert len(curve["series"]) == be.months_left


def test_breakeven_curve_net_of_cost_crosses_zero_at_the_break_even_month(svc):
    c = svc.refinance_chart("LN00001", svc.better_offers("LN00001")["scan"].candidates[0].offer_id)
    m = c["break_even_month"]
    assert m and c["series"][m - 1]["net_of_cost"] >= 0 and (m == 1 or c["series"][m - 2]["net_of_cost"] < 0)


def test_refinance_chart_refuses_an_offer_that_does_not_pass(svc):
    with pytest.raises(NotFound):
        svc.refinance_chart("LN00002", "OF0211")  # DC02: nothing passes
    with pytest.raises(NotFound):
        svc.refinance_chart("LN00001", "NOPE")


def test_loan_charts_for_the_demo_loans_are_complete_and_json_safe(svc):
    import json
    for loan_id in ("LN00001", "LN00003", "LN00005", "LN00008", "LN00010"):
        c = svc.loan_charts(loan_id)
        assert c["balance"][-1]["balance"] == 0 and c["interest_principal"] and c["emi_vs_tenure"]
        assert "today's benchmark" in c["assumption"]
        json.dumps(_plain(c))


def test_scenario_chart_has_the_base_case_first_and_every_row_json_safe(svc):
    import json
    rows = svc.scenario_chart("LN00005")["rows"]
    assert rows[0]["name"] == "base case" and rows[0]["emi_change"] == 0
    assert len(rows) == 7 and all("fails_affordability" in r for r in rows)
    json.dumps(_plain(rows))


# ---------------------------------------------------------------- review findings (16 Dec 2026)
from loanpilot.simulation import MAX_TENURE_MONTHS


def test_part_prepayments_are_in_the_money_chart_for_every_loan_that_has_one(svc):
    with_prepay = [l for l in svc.loans if svc.prepayments.get(l)]
    assert len(with_prepay) > 100
    for loan_id in with_prepay:
        c = svc.loan_charts(loan_id)
        series = c["interest_principal"]
        assert series[-1]["cumulative_principal"] == c["opening_balance"], loan_id  # EMI principal plus prepayments repays the whole loan
        assert series[-1]["cumulative_prepaid"] == sum(p.amount for p in svc.prepayments[loan_id]), loan_id
        assert all(r["paid"] == r["interest"] + r["principal"] + r["prepayment"] for r in series)


def test_interest_and_principal_add_up_for_every_loan_in_the_dataset(svc):
    for loan_id in svc.loans:
        c = svc.loan_charts(loan_id)
        last = c["interest_principal"][-1]
        assert last["cumulative_principal"] == c["opening_balance"], loan_id
        assert last["cumulative_interest"] == c["interest_in_schedule"], loan_id
        assert c["balance"][-1]["balance"] == 0, loan_id


def test_an_education_loans_chart_and_total_cost_agree_on_interest_and_show_the_moratorium(svc):
    c = svc.loan_charts("LN00017")
    t = svc.loan_total_cost("LN00017")
    assert c["moratorium_interest"] > 0 and c["opening_balance"] == c["sanctioned_amount"] + c["moratorium_interest"]
    assert c["total_interest"] == t["total_interest"] == t["cost"].total_interest  # one total, not two
    assert c["total_interest"] == c["interest_in_schedule"] + c["moratorium_interest"]
    assert t["moratorium_interest"] == c["moratorium_interest"]
    home = svc.loan_charts("LN00001")
    assert home["moratorium_interest"] == 0 and home["total_interest"] == home["interest_in_schedule"]


def test_emi_against_tenure_never_offers_a_tenure_the_rules_forbid(svc):
    for loan_id, row in svc.loans.items():
        c = svc.loan_charts(loan_id)
        pos = svc.position(loan_id)
        limit = MAX_TENURE_MONTHS[pos.loan_type] - pos.emis_paid
        assert c["emi_vs_tenure"], loan_id
        assert all(1 <= p["months"] <= limit for p in c["emi_vs_tenure"]), (loan_id, [p["months"] for p in c["emi_vs_tenure"]], limit)
    c = svc.loan_charts("LN01477")  # the reviewer's example: a home loan with 8 EMIs paid
    assert max(p["months"] for p in c["emi_vs_tenure"]) <= 360 - 8
