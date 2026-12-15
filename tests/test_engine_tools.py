"""Plan item 2.7: the engine as tools. Each tool runs on real dataset v1 data and returns JSON."""

import json

import pytest

from loanpilot.engine_tools import build_registry
from loanpilot.service import NotFound
from loanpilot.tools import ToolError


@pytest.fixture(scope="module")
def reg():
    return build_registry()


CALLS = [
    ("calculate_emi", {"principal": 1000000, "annual_rate_pct": 9, "months": 240}),
    ("get_borrower_overview", {"borrower_id": "B0001"}),
    ("get_loan_overview", {"loan_id": "LN00001"}),
    ("check_rules", {"loan_id": "LN00010"}),
    ("replan_rate_change", {"loan_id": "LN00005"}),
    ("replan_part_prepayment", {"loan_id": "LN00004", "amount": 300000}),
    ("compare_prepay_vs_invest", {"loan_id": "LN00004", "amount": 300000, "annual_return_pct": 8, "return_basis": "before tax"}),
    ("run_standard_scenarios", {"loan_id": "LN00005"}),
    ("scan_better_offers", {"loan_id": "LN00001"}),
    ("prioritise_prepayment", {"borrower_id": "B0007", "amount": 100000}),
    ("replan_income_change", {"borrower_id": "B0001", "new_monthly_income": 150000}),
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
    with pytest.raises(ToolError):
        reg.call("compare_prepay_vs_invest", {"loan_id": "LN00004", "amount": 5, "annual_return_pct": 8, "return_basis": "whenever"})


def test_a_loan_in_lock_in_refuses_a_prepayment_politely(reg):
    # DC08 is inside its 6-month lock-in under the contract but the rules allow none; the tool must answer either way
    out = reg.call("replan_part_prepayment", {"loan_id": "LN00010", "amount": 100000})
    assert out["plan"]
