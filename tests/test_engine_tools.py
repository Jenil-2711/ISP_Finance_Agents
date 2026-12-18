"""Plan item 2.7: the engine as tools. Each tool runs on real dataset v1 data and returns JSON."""

import json
from decimal import Decimal as D

import pytest

from loanpilot.engine_tools import build_registry
from loanpilot.service import NotFound
from loanpilot.tools import ToolError


@pytest.fixture(scope="module")
def reg():
    r = build_registry()
    r.service.give_investment_return("B0004", D(8), "before tax")  # values only a person can give (ADR 0001)
    r.service.give_conversion_fee("LN00013", D(0))
    return r


CALLS = [
    ("calculate_emi", {"principal": 1000000, "annual_rate_pct": 9, "months": 240}),
    ("get_borrower_overview", {"borrower_id": "B0001"}),
    ("get_loan_overview", {"loan_id": "LN00001"}),
    ("check_rules", {"loan_id": "LN00010"}),
    ("replan_rate_change", {"loan_id": "LN00005"}),
    ("replan_part_prepayment", {"loan_id": "LN00004", "amount": 300000}),
    ("compare_prepay_vs_invest", {"loan_id": "LN00004", "amount": 300000}),
    ("run_standard_scenarios", {"loan_id": "LN00005"}),
    ("run_custom_scenario", {"loan_id": "LN00005", "emi_change_inr": 5000}),
    ("scan_better_offers", {"loan_id": "LN00001"}),
    ("prioritise_prepayment", {"borrower_id": "B0007", "amount": 100000}),
    ("replan_income_change", {"borrower_id": "B0001", "new_monthly_income": 150000}),
    ("list_skills", {}),
    ("read_skill", {"skill": "calculate-emi"}),
    ("get_linked_rate", {"loan_id": "LN00001"}),
    ("get_loan_total_cost", {"loan_id": "LN00001"}),
    ("compare_loan_offers", {"amount": 2500000, "months": 240, "loan_type": "home", "credit_score": 780}),
    ("solve_tenure_for_emi", {"principal": 1000000, "annual_rate_pct": 9, "emi": 12000}),
    ("solve_amount_for_emi", {"emi_budget": 50000, "annual_rate_pct": 9, "months": 240}),
    ("detect_benchmark_changes", {"since": "2026-11-01"}),
    ("get_next_reset", {"loan_id": "LN00005"}),
    ("detect_life_events", {"borrower_id": "B0004", "since": "2026-10-01"}),
    ("get_minimum_emi", {"loan_id": "LN00005"}),
    ("get_moratorium_interest", {"loan_id": "LN00001"}),
    ("check_same_lender_repricing", {"loan_id": "LN00013"}),
    ("should_raise_refinance_alert", {"monthly_saving_now": 5000, "saving_when_declined": 3000}),
]


@pytest.mark.parametrize("name,args", CALLS, ids=[c[0] for c in CALLS])
def test_every_tool_runs_and_returns_json(reg, name, args):
    out = reg.call(name, args)
    assert json.dumps(out)


def test_every_tool_names_its_skill(reg):
    assert all(reg._tools[n].skill for n in reg.names())
    assert {c[0] for c in CALLS} == set(reg.names())  # a tool without a test fails here


def test_demo_case_answers_match_the_documented_findings(reg):
    pri = reg.call("prioritise_prepayment", {"borrower_id": "B0007", "amount": 100000})
    assert pri["ranked"][0]["loan_id"] == "LN00009"  # DC07: the 20.45% personal loan first
    rules = reg.call("check_rules", {"loan_id": "LN00010"})  # DC08: business loan, no charge or lock-in under R5
    assert rules["allowed"]["part_prepayment_pct"] == "0.00" or rules["allowed"]["part_prepayment_pct"] == "0"
    dc01 = reg.call("scan_better_offers", {"loan_id": "LN00001"})["scan"]
    assert dc01["candidates"], "DC01 should have a switch that pays"
    dc02 = reg.call("scan_better_offers", {"loan_id": "LN00002"})["scan"]
    assert not dc02["candidates"], "DC02 should stay"


def test_unknown_loan_is_a_tool_error_not_a_crash(reg):
    with pytest.raises(ToolError):
        reg.call("get_loan_overview", {"loan_id": "LN99999"})


def test_a_tool_cannot_take_extra_or_wrong_arguments(reg):
    with pytest.raises(ToolError):
        reg.call("get_loan_overview", {"loan_id": "LN00001", "amount": 5})
    with pytest.raises(ToolError):
        reg.call("replan_part_prepayment", {"loan_id": "LN00004", "amount": -5})
    with pytest.raises(ToolError, match="unexpected fields"):
        reg.call("compare_prepay_vs_invest", {"loan_id": "LN00004", "amount": 5, "annual_return_pct": 8})  # an agent cannot supply the return


def test_a_loan_in_lock_in_refuses_a_prepayment_politely(reg):
    # DC08 is inside its 6-month lock-in under the contract but the rules allow none; the tool must answer either way
    out = reg.call("replan_part_prepayment", {"loan_id": "LN00010", "amount": 100000})
    assert out["plan"]


def test_an_agent_cannot_supply_the_fee_or_the_return_only_the_person_can():  # ADR 0001
    fresh = build_registry()  # nothing given by the person yet
    for fee_arg in ({"loan_id": "LN00013"}, {"loan_id": "LN00013", "conversion_fee": 0}):
        with pytest.raises(ToolError, match="(fee your lender charges|unexpected fields)"):
            fresh.call("check_same_lender_repricing", fee_arg)
    with pytest.raises(ToolError, match="return you expect"):
        fresh.call("compare_prepay_vs_invest", {"loan_id": "LN00004", "amount": 300000})
    fresh.service.give_conversion_fee("LN00013", D("2500"))
    assert fresh.call("check_same_lender_repricing", {"loan_id": "LN00013"})["repricing"]["conversion_fee"] == "2500"
    fresh.service.give_investment_return("B0004", D(9), "after tax")
    out = fresh.call("compare_prepay_vs_invest", {"loan_id": "LN00004", "amount": 300000})
    assert out["assumed_return_pct"] == "9" and out["return_basis"] == "after tax"  # the result says whose assumption it is


def test_what_the_person_gives_is_checked():
    svc = build_registry().service
    with pytest.raises(ValueError):
        svc.give_conversion_fee("LN00013", D(-1))
    with pytest.raises(ValueError):
        svc.give_investment_return("B0004", D(50), "before tax")
    with pytest.raises(ValueError):
        svc.give_investment_return("B0004", D(8), "whenever")


def test_benchmark_changes_are_capped_newest_first_and_a_backwards_range_is_an_error(reg):
    out = reg.call("detect_benchmark_changes", {"since": "1990-01-01", "limit": 5})
    assert len(out["changes"]) == 5 and out["truncated"] and out["total_changes"] > 5
    dates = [c["effective_date"] for c in out["changes"]]
    assert dates == sorted(dates, reverse=True)
    assert len(json.dumps(out)) < 5000  # small enough for a model
    with pytest.raises(ToolError, match="later than"):
        reg.call("detect_benchmark_changes", {"since": "2026-12-01", "until": "2026-01-01"})


def test_no_saving_never_raises_an_alert(reg):
    assert reg.call("should_raise_refinance_alert", {"monthly_saving_now": 0})["raise_alert"] is False
    assert reg.call("should_raise_refinance_alert", {"monthly_saving_now": 100})["raise_alert"] is True
    assert reg.call("should_raise_refinance_alert", {"monthly_saving_now": 5000, "saving_when_declined": 3000})["raise_alert"] is True
    assert reg.call("should_raise_refinance_alert", {"monthly_saving_now": 3100, "saving_when_declined": 3000})["raise_alert"] is False


def test_new_tools_answer_the_documented_demo_questions(reg):
    assert reg.call("get_minimum_emi", {"loan_id": "LN00001"})["must_raise"] is False  # DC01: EMI was already raised to the minimum
    offers = reg.call("compare_loan_offers", {"amount": 4259639.18, "months": 200, "loan_type": "home", "credit_score": 760, "balance_transfer": True})
    assert offers["ranked"][0]["offer_id"] == "OF0211" and offers["ranked"][0]["is_teaser"]  # DC06: the teaser comes out cheapest
    assert reg.call("solve_tenure_for_emi", {"principal": 1000000, "annual_rate_pct": 9, "emi": 12000})["months"] > 0
    assert reg.call("get_moratorium_interest", {"loan_id": "LN00017"})["moratorium_interest"] not in ("0", "0.00")  # an education loan with a moratorium
    assert reg.call("get_moratorium_interest", {"loan_id": "LN00001"})["moratorium_interest"] in ("0", "0.00")


def test_a_bad_date_is_a_tool_error_not_a_crash(reg):
    with pytest.raises(ToolError):
        reg.call("detect_benchmark_changes", {"since": "last tuesday"})


def test_an_unknown_skill_is_a_tool_error(reg):
    with pytest.raises(ToolError):
        reg.call("read_skill", {"skill": "make-coffee"})


# ---------------------------------------------------------------- run_custom_scenario: the person's own what-if (skills 29 to 31)
def test_a_custom_scenario_is_priced_beside_the_base_case_in_each_form(reg):
    base = reg.call("run_custom_scenario", {"loan_id": "LN00005", "emi_change_inr": 5000})["rows"]
    assert [r["result"]["name"] for r in base] == ["base case", "EMI +₹5000"]
    assert base[1]["result"]["emi"] == "36361.24" and int(base[1]["result"]["months"]) < int(base[0]["result"]["months"])
    shift = reg.call("run_custom_scenario", {"loan_id": "LN00005", "benchmark_shift_pct": 1, "from_date": "2027-03-05"})["rows"]
    assert int(shift[1]["result"]["months"]) > int(shift[0]["result"]["months"])  # a rate rise lengthens the loan


@pytest.mark.parametrize("args, why", [
    ({"loan_id": "LN00005"}, "name at least one change"),
    ({"loan_id": "LN00005", "from_date": "2027-03-05"}, "a date only goes with a benchmark move"),
    ({"loan_id": "LN00005", "benchmark_shift_pct": 1, "from_date": "2020-01-01"}, "on or after"),
    ({"loan_id": "LN00003", "benchmark_shift_pct": 1}, "fixed-rate"),
])
def test_a_custom_scenario_that_makes_no_sense_is_refused(reg, args, why):
    with pytest.raises(ToolError) as e:
        reg.call("run_custom_scenario", args)
    assert why in str(e.value)


def test_a_custom_scenario_outside_the_schema_limits_is_refused(reg):
    for bad in ({"emi_change_pct": 500}, {"benchmark_shift_pct": 9}, {"income_change_pct": -100}, {"emi_change_inr": 10_000_000}):
        with pytest.raises(ToolError):
            reg.call("run_custom_scenario", {"loan_id": "LN00005", **bad})


def test_an_emi_cut_to_nothing_is_a_recorded_failure_beside_the_base_case(reg):
    rows = reg.call("run_custom_scenario", {"loan_id": "LN00005", "emi_change_inr": -40000})["rows"]
    assert rows[0]["result"]["name"] == "base case" and "must be more than zero" in rows[1]["result"]["error"]


def test_the_engines_hand_over_signals_are_a_type_the_tool_layer_passes_on(reg, monkeypatch):
    from loanpilot.engine import MustHandOver
    from loanpilot.tools import ToolHandOver
    original = reg.service.position
    monkeypatch.setattr(reg.service, "position", lambda loan_id: original(loan_id).with_(emi=D(1)))
    with pytest.raises(ToolHandOver) as e:
        reg.call("replan_rate_change", {"loan_id": "LN00003"})  # a fixed loan: no reset to rescue an EMI of 1 rupee
    assert isinstance(e.value, ToolError) and "does not cover the interest" in e.value.reason
    assert issubclass(MustHandOver, ValueError)


def test_a_part_prepayment_bigger_than_the_savings_is_marked_not_affordable(reg):
    plan = reg.call("replan_part_prepayment", {"loan_id": "LN00003", "amount": 300000})["plan"]  # B0003 holds 1,50,000
    assert plan["no_prepayment"]["affordability"] is None and plan["reduce_tenure"]["affordability"] == "not affordable" == plan["reduce_emi"]["affordability"]
    within = reg.call("replan_part_prepayment", {"loan_id": "LN00003", "amount": 100000})["plan"]
    assert within["reduce_tenure"]["affordability"] is None


def test_the_loan_order_says_whether_the_amount_is_within_the_savings(reg):
    assert reg.call("prioritise_prepayment", {"borrower_id": "B0007", "amount": 300000})["within_savings"] is True
    assert reg.call("prioritise_prepayment", {"borrower_id": "B0007", "amount": 900000})["within_savings"] is False  # B0007 holds 8,00,000
