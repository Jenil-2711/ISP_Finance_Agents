"""Tests for group D (re-planning, skills 21-27 and 49) and group E (scenarios, skills 29-31)."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal as D

import pytest

from loanpilot.dataset.config import AS_OF
from loanpilot.dataset.io import DATA_V1, contract_from_row, load_rate_source, prepayments_by_loan, read_csv
from loanpilot.dates import add_months
from loanpilot.engine.replan import charge
from loanpilot.engine import (
    PlanningRates,
    Scenario,
    compare_scenarios,
    emi_to_finish_in,
    minimum_emi,
    moratorium_interest,
    next_period_rate,
    next_reset,
    position_from_row,
    prepay_vs_invest,
    prioritise_prepayment,
    replan_income_drop,
    replan_income_rise,
    replan_part_prepayment,
    replan_rate_change,
    return_on_prepayment,
    run_off,
    run_scenarios,
    schedule,
    standard_scenarios,
)
from loanpilot.loan_math import emi
from loanpilot.money import ZERO, ceil_paise, to_paise
from loanpilot.profile import build_profile
from loanpilot.simulation import MAX_TENURE_MONTHS, Prepayment


@pytest.fixture(scope="module")
def t():
    return {n: read_csv(DATA_V1 / f"{n}.csv") for n in ["loans", "borrowers", "life_events", "lenders"]}


@pytest.fixture(scope="module")
def ltype(t):
    return {l["lender_id"]: l["lender_type"] for l in t["lenders"]}


@pytest.fixture(scope="module")
def base_rates():
    return load_rate_source()


@pytest.fixture(scope="module")
def rates(base_rates):
    return PlanningRates(base_rates, AS_OF)


@pytest.fixture(scope="module")
def prepay(t):
    return prepayments_by_loan(t["life_events"])


@pytest.fixture(scope="module")
def pos(t, rates, prepay, ltype):
    rows = {r["loan_id"]: r for r in t["loans"]}
    return lambda loan_id: position_from_row(rows[loan_id], rates, AS_OF, prepay.get(loan_id, []), lender_type=ltype[rows[loan_id]["lender_id"]])


def row(t, loan_id):
    return next(r for r in t["loans"] if r["loan_id"] == loan_id)


def profile(t, borrower_id, income=None):
    b = next(b for b in t["borrowers"] if b["borrower_id"] == borrower_id)
    return build_profile(b, t["loans"], income)


# ---------------------------------------------------------------- run-off (shared by every skill here)
def test_run_off_matches_the_full_schedule_for_every_loan(t, rates, prepay, ltype):
    for r in t["loans"]:
        p = prepay.get(r["loan_id"], [])
        position = position_from_row(r, rates, AS_OF, p, lender_type=ltype[r["lender_id"]])
        ro = run_off(position, rates)
        tail = schedule(contract_from_row(r), rates, p).rows[position.emis_paid:]
        assert list(ro.payments) == [x.payment for x in tail], r["loan_id"]
        assert ro.total_interest == sum((x.interest for x in tail), ZERO), r["loan_id"]


def test_position_matches_stored_values(t, pos):
    for loan_id in ["LN00001", "LN00003", "LN00005", "LN00010"]:
        r, p = row(t, loan_id), pos(loan_id)
        assert p.balance == D(r["outstanding_principal_inr"]) and p.emi == D(r["emi_inr"])


# ---------------------------------------------------------------- 26 enforce-minimum-emi
def test_minimum_emi_reproduces_the_dc01_raise(t, base_rates):
    s = schedule(contract_from_row(row(t, "LN00001")), base_rates, until=AS_OF)
    raised = [i for i, r in enumerate(s.rows) if r.emi_raised]
    assert raised
    for i in raised:
        before, now = s.rows[i - 1], s.rows[i]
        got, was_raised = minimum_emi(before.closing_balance, now.rate_pct, i, "home", before.emi)
        assert was_raised and got == now.emi


def test_minimum_emi_leaves_a_big_enough_emi_alone():
    assert minimum_emi(D("1000000"), D("9"), 10, "car", D("50000")) == (D("50000"), False)


def test_minimum_emi_at_the_maximum_tenure_hands_over():
    with pytest.raises(ValueError, match="hand over"):
        minimum_emi(D("1000"), D("9"), MAX_TENURE_MONTHS["personal"], "personal", D("10"))


# ---------------------------------------------------------------- 27 calculate-moratorium-interest
def test_moratorium_interest_is_simple_interest_month_by_month(t, base_rates):
    rows = [r for r in t["loans"] if int(r["moratorium_months"] or 0) > 0]
    assert rows
    for r in rows:
        c = contract_from_row(r)
        expected = ZERO
        for i in range(c.moratorium_months):
            start = add_months(c.first_emi_date, -1 - c.moratorium_months + i)
            expected += to_paise(c.sanctioned_amount * base_rates.loan_rate_on(c.terms, start) / D(1200))
        assert moratorium_interest(c, base_rates) == expected, r["loan_id"]


# ---------------------------------------------------------------- 21 replan-rate-change
def test_emi_to_finish_in_is_the_smallest_that_fits(pos, rates):
    p = pos("LN00005")
    target = 119
    e = emi_to_finish_in(p, rates, target)
    assert run_off(p.with_(emi=e), rates).months <= target
    assert run_off(p.with_(emi=e - D("0.01")), rates).months > target


def test_dc05_rate_change_options(pos, rates):
    p = pos("LN00005")
    keep, end, mix = replan_rate_change(p, rates)
    assert keep.emi == D("31361.24") and keep.months == run_off(p, rates).months
    assert end.months == 180 - 61  # finishes on the original end date
    assert mix.emi == ceil_paise((keep.emi + end.emi) / 2)  # D-024
    assert keep.months > mix.months > end.months
    assert keep.total_interest > mix.total_interest > end.total_interest


def test_switch_to_fixed_option(pos, rates):
    p = pos("LN00005")
    options = replan_rate_change(p, rates, fixed_rate_pct=D("9.50"), fixed_switch_fee=D("5000"))
    fixed = options[-1]
    assert fixed.months == options[0].months
    assert fixed.emi == emi(p.balance, D("9.50"), options[0].months)
    assert fixed.extra_cost == D("5000") and fixed.total == fixed.total_interest + D("5000")


# ---------------------------------------------------------------- 22 replan-part-prepayment
def test_dc03_prepayment_with_its_charge(pos, rates):
    plan = replan_part_prepayment(pos("LN00003"), rates, D("100000"))
    assert plan.charge == D("3966.19") and plan.prepaid == D("96033.80")  # 3.5% in the DC03 contract, plus 18% GST (D-026), taken out of the amount (D-054)
    assert D("0") <= plan.amount - (plan.prepaid + plan.charge) < D("0.02")  # the amount is all the money spent: what reaches the loan plus the charge (a paisa of rounding is never overspent)
    assert plan.reduce_tenure.months < plan.no_prepayment.months
    assert plan.reduce_emi.months == plan.no_prepayment.months  # fixed rate: the tenure is kept exactly
    assert plan.reduce_emi.emi < plan.no_prepayment.emi
    assert plan.net_saving_reduce_tenure > plan.net_saving_reduce_emi > 0


@pytest.mark.parametrize("option", ["reduce_tenure", "reduce_emi"])
def test_prepayment_matches_the_schedule_rules(t, rates, pos, option):
    # The same prepayment through the schedule (as the dataset applies it) and through skill 22.
    amount = D("200000")
    plan = replan_part_prepayment(pos("LN00004"), rates, amount)  # floating home loan: the rules allow no charge
    assert plan.charge == ZERO
    full = schedule(contract_from_row(row(t, "LN00004")), rates, [Prepayment(AS_OF, amount, option)])
    paid = pos("LN00004").emis_paid
    tail_interest = sum((r.interest for r in full.rows[paid:]), ZERO)
    chosen = plan.reduce_tenure if option == "reduce_tenure" else plan.reduce_emi
    assert chosen.total_interest == tail_interest
    assert chosen.months == len(full.rows) - paid


def test_prepayment_refuses_bad_amounts(pos, rates):
    p = pos("LN00003")
    with pytest.raises(ValueError, match="foreclosure"):
        replan_part_prepayment(p, rates, p.balance * 2)  # the amount is all the money spent: even after the charge it clears the loan
    with pytest.raises(ValueError):
        replan_part_prepayment(p, rates, ZERO)


# ---------------------------------------------------------------- 23 compare-prepay-vs-invest
def test_prepay_vs_invest_at_zero_return_adds_up(pos, rates):
    r = prepay_vs_invest(pos("LN00004"), rates, D("300000"), ZERO, "after tax")
    assert r.invest_value == D("300000")
    # Freed money = the amount prepaid + the interest saved, exactly.
    assert r.prepay_value == r.prepaid + r.interest_saved


def test_prepay_vs_invest_break_even_at_the_loan_rate(pos, rates):
    # A fixed 10.40% loan with no charge: investing at 10.40% should come out almost equal.
    no_charge = pos("LN00008").with_(part_prepayment_charge_pct=ZERO)  # a maths check, so the charge is removed on purpose
    r = prepay_vs_invest(no_charge, rates, D("100000"), D("10.40"), "before tax")
    assert abs(r.difference) < D("0.001") * r.invest_value
    assert prepay_vs_invest(no_charge, rates, D("100000"), D("8"), "before tax").difference < 0
    assert prepay_vs_invest(no_charge, rates, D("100000"), D("13"), "before tax").difference > 0


def test_prepay_vs_invest_keeps_the_buffer_and_needs_a_stated_basis(pos, rates):
    r = prepay_vs_invest(pos("LN00004"), rates, D("300000"), D("7"), "before tax", available_savings=D("450000"), keep_buffer=D("200000"))
    assert r.usable == D("250000")
    with pytest.raises(ValueError):
        prepay_vs_invest(pos("LN00004"), rates, D("300000"), D("7"), "guess")


def test_prepay_vs_invest_takes_the_charge_out(pos, rates):
    r = prepay_vs_invest(pos("LN00003"), rates, D("104130"), D("7"), "before tax")
    assert r.prepaid == D("100000.00") and r.charge == D("4130.00")  # 3.5% charge + 18% GST


# ---------------------------------------------------------------- 24 replan-income-drop
def test_income_drop_stretching(t, pos, rates):
    old = profile(t, "B0007")
    new = profile(t, "B0007", old.monthly_net_income / 2)
    ids = ["LN00007", "LN00008", "LN00009"]
    plan = replan_income_drop(old, new, {i: pos(i) for i in ids}, rates)
    expected = (new.total_emi * 100 / new.monthly_net_income).quantize(D("0.01"), rounding=ROUND_HALF_UP)
    assert plan.after.emi_share_pct == expected and plan.after.emi_share_pct > plan.before.emi_share_pct
    for loan_id, keep, stretched in plan.stretch_options:
        p = pos(loan_id)
        assert stretched.emi <= keep.emi
        assert stretched.months <= MAX_TENURE_MONTHS[p.loan_type] - p.emis_paid
        assert stretched.total_interest >= keep.total_interest  # stretching costs more interest
    lower = sum((k.emi - s.emi for _, k, s in plan.stretch_options), ZERO)
    assert plan.after_stretching_all.total_emi == new.total_emi - lower


# ---------------------------------------------------------------- 25 replan-income-rise
def test_income_rise_options(pos, rates):
    options = replan_income_rise(pos("LN00004"), rates, extra_emi=D("5000"))
    base, *rest = options
    assert all(o.months <= base.months and o.total_interest < base.total_interest for o in rest)
    assert [o.months for o in rest[:3]] == sorted((o.months for o in rest[:3]), reverse=True)


# ---------------------------------------------------------------- 49 prioritise-loan-prepayment
def test_return_on_prepayment_of_a_plain_loan_is_its_rate():
    principal, rate, n = D("500000"), D("12"), 48
    e = emi(principal, rate, n)
    assert abs(return_on_prepayment(principal, [e] * n) - rate) <= D("0.02")


def test_dc07_order(pos, rates):
    ids = ["LN00007", "LN00008", "LN00009"]
    ranked, dropped = prioritise_prepayment({i: pos(i) for i in ids}, rates, D("300000"))
    assert dropped == ()
    assert [c.loan_id for c in ranked] == ["LN00009", "LN00007", "LN00008"]
    personal = ranked[0]
    assert personal.charge == charge(personal.prepaid, D("3.5"))  # 3.5% part-prepayment charge plus GST
    assert D("299999.90") <= personal.prepaid + personal.charge <= D("300000")  # all the money used, never more
    assert personal.return_pct > D("12")  # far above the other loans, even after the charge
    home = ranked[1]
    assert home.charge == ZERO
    # The home loan has no charge, so its return is its own rate (8.65% after the next reset).
    home_terms = pos("LN00007").terms
    after_reset = next_reset(home_terms, AS_OF, load_rate_source(), AS_OF).next_rate_pct
    assert abs(home.return_pct - after_reset) <= D("0.05")


def test_priority_drops_loans_in_lock_in_and_handles_closing(pos, rates):
    locked = pos("LN00008").with_(lock_in_end=date(2100, 1, 1))
    ranked, dropped = prioritise_prepayment({"LN00008": locked, "LN00009": pos("LN00009")}, rates, D("400000"))
    assert [d[0] for d in dropped] == ["LN00008"]
    (only,) = ranked
    base = to_paise(pos("LN00009").balance * D("4.5") / 100)
    assert only.closes_loan and only.charge == base + to_paise(base * D("0.18"))  # foreclosure charge + GST


@pytest.fixture(scope="module")
def pos_on(t, rates, prepay, ltype):
    rows = {r["loan_id"]: r for r in t["loans"]}

    def make(loan_id, on):
        events = [p for p in prepay.get(loan_id, []) if p.event_date <= on]
        return position_from_row(rows[loan_id], rates, on, events, lender_type=ltype[rows[loan_id]["lender_id"]])
    return make


# Review finding H2/H3: the rules, not the contract, decide charges and lock-in.
def test_dc08_contract_charges_and_lock_in_are_never_used(pos, pos_on, rates):
    p = pos("LN00010")  # contract: 3.5% charges and a 6-month lock-in; rule R5 allows neither
    assert (p.part_prepayment_charge_pct, p.foreclosure_charge_pct, p.lock_in_end) == (ZERO, ZERO, None)
    assert replan_part_prepayment(p, rates, D("100000")).charge == ZERO
    assert prepay_vs_invest(p, rates, D("100000"), D("7"), "before tax").charge == ZERO
    early = pos_on("LN00010", date(2026, 5, 10))  # inside the contract's lock-in
    ranked, dropped = prioritise_prepayment({"LN00010": early}, rates, D("100000"))
    assert dropped == () and ranked[0].charge == ZERO


# Review finding H1: an amount just under what closes a loan.
def test_priority_near_the_closing_threshold(pos, rates):
    p = pos("LN00009")  # 3.5% part-prepayment, 4.5% foreclosure
    to_close = p.balance + charge(p.balance, D("4.5"))
    ranked, dropped = prioritise_prepayment({"LN00009": p}, rates, D("325000"))
    assert ranked == () and "closing the loan needs" in dropped[0][1]
    (closing,), _ = prioritise_prepayment({"LN00009": p}, rates, to_close)
    assert closing.closes_loan and closing.prepaid == p.balance and closing.charge == charge(p.balance, D("4.5"))
    (part,), _ = prioritise_prepayment({"LN00009": p}, rates, D("300000"))
    assert not part.closes_loan and part.prepaid < p.balance


# Review findings M7/M8: one lock-in test, used by the rules and the engine alike.
@pytest.mark.parametrize("on, locked", [(date(2026, 9, 11), True), (date(2026, 9, 12), False)])
def test_lock_in_boundary_is_the_same_everywhere(t, ltype, pos_on, on, locked):
    from loanpilot.rules import prepayment_charge
    row = next(r for r in t["loans"] if r["loan_id"] == "LN00003")  # lock-in ends 12 September 2026
    assert prepayment_charge(row, ltype[row["lender_id"]], on, "part_prepayment", D("1")).in_lock_in == locked
    assert pos_on("LN00003", on).in_lock_in == locked


def test_prepaying_in_a_lock_in_is_refused(pos_on, rates):
    p = pos_on("LN00003", date(2026, 3, 10))
    with pytest.raises(ValueError, match="lock-in"):
        replan_part_prepayment(p, rates, D("50000"))
    with pytest.raises(ValueError, match="lock-in"):
        prepay_vs_invest(p, rates, D("50000"), D("7"), "before tax")


# Review finding M1: the smallest EMI, also when rates fall.
def test_emi_to_finish_in_with_falling_rates(pos, base_rates):
    from loanpilot.engine import BenchmarkShift
    p = pos("LN00005")
    falling = PlanningRates(base_rates, AS_OF, [BenchmarkShift(AS_OF, D("-1.00"))])
    e = emi_to_finish_in(p, falling, 119)
    assert run_off(p.with_(emi=e), falling).months <= 119
    assert run_off(p.with_(emi=e - D("0.01")), falling).months > 119
    assert e < emi(p.balance, next_period_rate(p, falling), 119)  # the rate falls later, so less is needed


def test_emi_to_finish_in_on_a_fixed_loan(pos, rates):
    p = pos("LN00008")
    left = run_off(p, rates).months
    e = emi_to_finish_in(p, rates, left)
    assert e <= p.emi
    assert run_off(p.with_(emi=e), rates).months <= left  # e itself fits
    assert run_off(p.with_(emi=e - D("0.01")), rates).months > left


def test_emi_to_finish_in_never_relies_on_a_later_raise(pos, rates):
    p = pos("LN00001")
    allowed = MAX_TENURE_MONTHS["home"] - p.emis_paid
    e = emi_to_finish_in(p, rates, allowed)
    on_time = run_off(p.with_(emi=e), rates)
    assert not on_time.emi_raised and on_time.months <= allowed
    with pytest.raises(ValueError):  # one paisa less cannot finish within the maximum on its own
        short = run_off(p.with_(emi=e - D("0.01")), rates)
        assert short.emi_raised or short.months > allowed
        raise ValueError("does not fit")


# Review finding M2: an EMI that does not cover the interest.
def test_run_off_refuses_a_growing_balance(pos, rates):
    with pytest.raises(ValueError, match="does not cover the interest"):
        run_off(pos("LN00001").with_(emi=D("1")), rates)


# Review finding M3: losses are real numbers, not a fixed -1.
def _two_month_return(outlay, f1, f2):
    """Independent closed form: outlay = f1 x + f2 x^2 with x = 1 / (1 + r)."""
    import math
    x = (-f1 + math.sqrt(f1 * f1 + 4 * f2 * outlay)) / (2 * f2)
    return (1 / x - 1) * 1200


def test_return_on_prepayment_can_be_negative():
    a = return_on_prepayment(D("105.31"), [D("50.42"), D("50.00")])
    b = return_on_prepayment(D("200"), [D("50"), D("50")])
    assert a < 0 and b < 0 and b < a
    assert abs(float(a) - _two_month_return(105.31, 50.42, 50.00)) < 0.01
    assert abs(float(b) - _two_month_return(200, 50, 50)) < 0.01
    assert abs(float(return_on_prepayment(D("100"), [D("60"), D("60")])) - _two_month_return(100, 60, 60)) < 0.01
    with pytest.raises(ValueError):
        return_on_prepayment(D("0"), [D("10")])
    with pytest.raises(ValueError):
        return_on_prepayment(D("10"), [D("0")])


# Review finding M11: missing skill steps.
def test_income_rise_checks_affordability(t, pos, rates):
    p = pos("LN00004")
    options = replan_income_rise(p, rates, profile=profile(t, "B0004"))
    assert all(o.affordability in ("ok", "stretched", "not affordable") for o in options)
    tight = profile(t, "B0004", D("20000"))
    assert replan_income_rise(p, rates, profile=tight)[-1].affordability == "not affordable"


def test_prepay_vs_invest_reports_the_net_saving(pos, rates):
    # Cross-check against skill 22, which works the same prepayment out its own way.
    r = prepay_vs_invest(pos("LN00003"), rates, D("104130"), D("7"), "before tax")
    plan = replan_part_prepayment(pos("LN00003"), rates, D("104130"))  # the same amount, the same meaning (D-054)
    assert r.prepaid == plan.prepaid == D("100000.00") and r.charge == plan.charge == D("4130.00")
    assert r.net_interest_saved == plan.net_saving_reduce_tenure


# ---------------------------------------------------------------- 29-31 scenarios
def test_standard_scenarios():
    floating = standard_scenarios("floating", AS_OF)
    fixed = standard_scenarios("fixed", AS_OF)
    assert len(floating) == 6 and len(fixed) == 2
    assert not any(s.benchmark_shift_pct for s in fixed)


def test_scenarios_move_the_right_way(t, pos, base_rates):
    p = pos("LN00005")
    results = run_scenarios(p, base_rates, AS_OF, standard_scenarios("floating", AS_OF), profile(t, "B0005"))
    by = {r.name: r for r in results}
    base = by["base case"]
    assert base.months == run_off(p, PlanningRates(base_rates, AS_OF)).months
    assert by["benchmark +0.50 points"].months > by["benchmark +0.25 points"].months > base.months
    assert by["benchmark -0.50 points"].months < by["benchmark -0.25 points"].months < base.months
    assert by["EMI +10%"].months < base.months
    assert by["income -20%"].months == base.months  # income does not change the loan itself


def test_benchmark_scenarios_do_not_touch_a_fixed_loan(pos, base_rates):
    p = pos("LN00003")
    results = run_scenarios(p, base_rates, AS_OF, (Scenario("up", D("1"), AS_OF),))
    assert results[0].total_interest == results[1].total_interest


def test_a_failed_scenario_is_recorded_and_the_rest_run(pos, base_rates):
    p = pos("LN00005")
    results = run_scenarios(p, base_rates, AS_OF, (Scenario("impossible", D("-20"), AS_OF), Scenario("EMI +10%", emi_change_pct=D("10"))))
    assert results[1].error and results[2].error is None
    rows = compare_scenarios(results)
    assert rows[0].result.name == "base case"
    assert rows[-1].result.name == "impossible"


def test_compare_scenarios_marks_unaffordable_rows(t, pos, base_rates):
    p = pos("LN00005")
    low_income = profile(t, "B0005", D("30000"))
    rows = compare_scenarios(run_scenarios(p, base_rates, AS_OF, standard_scenarios("floating", AS_OF), low_income))
    # B0005 on ₹30,000 a month: expenses alone plus the ₹31,361.24 EMI exceed income, so every row fails.
    assert low_income.monthly_net_income - low_income.monthly_expenses - D("31361.24") < 0
    assert all(r.fails_affordability and r.result.affordability_status == "not affordable" for r in rows)
    normal = compare_scenarios(run_scenarios(p, base_rates, AS_OF, standard_scenarios("floating", AS_OF), profile(t, "B0005")))
    assert not normal[0].fails_affordability


def test_compare_scenarios_orders_by_impact(pos, base_rates):
    p = pos("LN00005")
    rows = compare_scenarios(run_scenarios(p, base_rates, AS_OF, standard_scenarios("floating", AS_OF)))
    impacts = [abs(r.interest_change) for r in rows[1:]]
    assert impacts == sorted(impacts, reverse=True)
    for r in rows[1:]:
        assert r.interest_change == r.result.total_interest - rows[0].result.total_interest


# ---------------------------------------------------------------- second review
def test_rate_change_refuses_a_target_past_the_maximum(pos, rates):  # N9
    p = pos("LN00003")  # fixed personal loan: 60 months at most
    with pytest.raises(ValueError, match="maximum"):
        replan_rate_change(p, rates, target_months=200)
    replan_rate_change(p, rates, target_months=MAX_TENURE_MONTHS["personal"] - p.emis_paid)  # the limit itself is fine


def test_run_off_refuses_to_pass_the_maximum(pos, rates):  # N9
    p = pos("LN00003")
    slow = emi(p.balance, next_period_rate(p, rates), 100)  # covers the interest, but needs 100 months
    with pytest.raises(ValueError, match="maximum"):
        run_off(p.with_(emi=slow), rates)


def test_a_scenario_past_the_maximum_is_recorded_as_failed(pos, base_rates):  # N9
    results = run_scenarios(pos("LN00003"), base_rates, AS_OF, (Scenario("EMI -60%", emi_change_pct=D("-60")),))
    assert results[1].error and "maximum" in results[1].error


def test_rate_change_options_say_if_affordable_and_name_the_direction(t, pos, rates):  # N13, N17
    p = pos("LN00005")
    options = replan_rate_change(p, rates, profile=profile(t, "B0005"))
    assert all(o.affordability in ("ok", "stretched", "not affordable") for o in options)
    assert options[1].name == "keep the end date, raise the EMI"
    longer = replan_rate_change(p, rates, target_months=200)  # more months than keeping the EMI needs
    assert longer[1].name == "keep the end date, lower the EMI" and longer[1].emi < p.emi


def test_buffer_is_kept_without_savings_and_cannot_be_negative(pos, rates):  # N10, N16
    r = prepay_vs_invest(pos("LN00004"), rates, D("300000"), D("7"), "before tax", keep_buffer=D("200000"))
    assert r.usable == D("100000")
    with pytest.raises(ValueError):
        prepay_vs_invest(pos("LN00004"), rates, D("100000"), D("7"), "before tax", available_savings=D("100000"), keep_buffer=D("-50000"))


def test_income_rise_refuses_a_cut(pos, rates):  # N16
    with pytest.raises(ValueError):
        replan_income_rise(pos("LN00004"), rates, extra_emi=D("-3000"))
    with pytest.raises(ValueError):
        replan_income_rise(pos("LN00004"), rates, raises_pct=(D("-5"),))


def test_a_free_loan_passes_a_chain_of_close_charged_ones():  # N15
    from loanpilot.engine.replan import PrepaymentChoice, order_choices
    a = PrepaymentChoice("A", D("1"), D("10"), D("5"), D("10.05"), False)
    b = PrepaymentChoice("B", D("1"), D("10"), D("5"), D("10.00"), False)
    c = PrepaymentChoice("C", D("1"), D("0"), D("5"), D("9.95"), False)
    far = PrepaymentChoice("F", D("1"), D("0"), D("5"), D("9.00"), False)
    assert [x.loan_id for x in order_choices([a, b, c, far])] == ["C", "A", "B", "F"]


def test_a_prepayment_amount_means_the_same_in_every_tool_all_the_money_spent_charge_included(pos, rates):
    """D-054: replan_part_prepayment, prepay_vs_invest and prioritise_prepayment agree on what the amount is and on what the charge is."""
    amount = D("100000")
    plan = replan_part_prepayment(pos("LN00003"), rates, amount)
    invest = prepay_vs_invest(pos("LN00003"), rates, amount, D("7"), "after tax")
    ranked = {c.loan_id: c for c in prioritise_prepayment({"LN00003": pos("LN00003")}, rates, amount)[0]}["LN00003"]
    assert (plan.prepaid, plan.charge) == (invest.prepaid, invest.charge) == (ranked.prepaid, ranked.charge)
    assert D("0") <= amount - (plan.prepaid + plan.charge) < D("0.02")
    free = replan_part_prepayment(pos("LN00004"), rates, amount)  # a loan with no charge: everything reaches the loan
    assert free.prepaid == amount and free.charge == ZERO
