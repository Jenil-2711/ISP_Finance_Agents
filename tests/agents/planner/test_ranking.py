"""The Planner's ranking is pure code: given priced options and a goal, the engine's order, with flags and 'close' options."""

from decimal import Decimal

import pytest

from loanpilot.agents.planner.ranking import CLOSE_RS, FINISH_SOONER, LOWEST_COST, LOWEST_EMI, Candidate, Decision, close_with, engine_order, total_cost

D = Decimal


def cand(i, emi, months, interest, extra="0", status=None):
    figs = {"emi": emi, "months": str(months), "end_date": "2040-01-05", "total_interest": interest, "extra_cost": extra}
    return Candidate(f"d1.{i}", f"option {i}", figs, status)


def decision(*cands):
    return Decision("d1", "test", "options", tuple(cands))


def test_total_cost_is_interest_plus_charges():
    assert total_cost(cand(1, "100", 10, "5000", "250.50")) == D("5250.50")


def test_the_goals_rank_differently():
    d = decision(cand(1, "30000", 100, "900000"), cand(2, "40000", 60, "700000"), cand(3, "25000", 140, "1100000"))
    assert engine_order(d, LOWEST_COST) == ("d1.2", "d1.1", "d1.3")
    assert engine_order(d, LOWEST_EMI) == ("d1.3", "d1.1", "d1.2")
    assert engine_order(d, FINISH_SOONER) == ("d1.2", "d1.1", "d1.3")


def test_a_charge_counts_in_the_total_cost():
    d = decision(cand(1, "100", 10, "5000"), cand(2, "100", 8, "4000", "1500"))  # 4000 + 1500 > 5000
    assert engine_order(d, LOWEST_COST) == ("d1.1", "d1.2")


def test_a_flagged_option_is_left_out_of_the_order_and_listed_as_blocked():
    d = decision(cand(1, "100", 10, "1000", status="not affordable"), cand(2, "100", 10, "2000", status="stretched"), cand(3, "100", 10, "3000", status="ok"))
    assert engine_order(d, LOWEST_COST) == ("d1.3",)
    assert [w for w, _ in d.blocked] == ["option 1", "option 2"] and all("marks it" in why for _, why in d.blocked)


def test_nothing_eligible_gives_an_empty_order():
    d = decision(cand(1, "100", 10, "1000", status="not affordable"))
    assert engine_order(d, LOWEST_COST) == () and d.eligible == ()


@pytest.mark.parametrize("gap, close", [("0", True), ("999.99", True), ("1000", True), ("1000.01", False)])
def test_options_within_a_thousand_rupees_are_close(gap, close):
    d = decision(cand(1, "100", 10, "10000"), cand(2, "100", 10, str(D("10000") + D(gap))))
    assert (close_with(d, LOWEST_COST) == ("d1.2",)) is close
    assert CLOSE_RS == 1000


def test_close_is_only_judged_on_total_cost():
    d = decision(cand(1, "100", 10, "10000"), cand(2, "100", 10, "10001"))
    assert close_with(d, LOWEST_EMI) == () and close_with(d, FINISH_SOONER) == ()


def test_an_unknown_goal_is_refused():
    with pytest.raises(ValueError):
        engine_order(decision(cand(1, "1", 1, "1")), "highest return")
