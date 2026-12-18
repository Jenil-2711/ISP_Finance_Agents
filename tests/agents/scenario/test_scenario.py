"""The Scenario agent (plan item 4.2), tested on the fake client: no internet, no real AI.

A good test here checks outside behaviour: given this event and these scripted tool calls, these options (equal to the
engine's own), this stop, or this refusal come out.
"""

import json
from decimal import Decimal

import pytest

from loanpilot.agent import Budget, RunLog
from loanpilot.agents.scenario import ScenarioRequest, run_or_hand_over, run_scenario_agent, scenario_registry, scenario_runtime
from loanpilot.agents.scenario.agent import _options_in
from loanpilot.llm import FakeClient, LLMResponse, ToolCall, Usage
from loanpilot.role_cards import allowed_tools
from loanpilot.service import LoanPilotService
from loanpilot.store import KnownPersonalData, Store

D = Decimal


@pytest.fixture()
def svc():
    return LoanPilotService()  # a fresh one each time: what the person gave (a return) must not leak between tests


def call(name, **args):
    return LLMResponse(tool_calls=(ToolCall(f"c-{name}", name, args),), usage=Usage(10, 5), stop_reason="tool_use")


def say(text):
    return LLMResponse(text=text, usage=Usage(10, 5))


def make(tmp_path, svc, request, script, cap=D(100)):
    client = FakeClient(script)
    log = RunLog(tmp_path / "log.jsonl", KnownPersonalData())
    rt = scenario_runtime(client, svc, request, log, Budget(cap, cap), model="m")
    return rt, client, log


def run(tmp_path, svc, request, script, **kw):
    rt, client, log = make(tmp_path, svc, request, script, **kw)
    return run_scenario_agent(request, svc, rt, "run-1"), client


def same_as_engine(option, o):
    """An option equals the engine's own Option (or scenario row) in every figure."""
    return (option.emi, option.months, option.end_date, option.total_interest) == (str(o.emi), str(o.months), str(o.end_date), str(o.total_interest))


# ---------------------------------------------------------------- the tools the agent gets
def test_the_agent_gets_exactly_the_tools_on_its_role_card(svc):
    request = ScenarioRequest("rate_change", "B0005", "LN00005")
    assert scenario_registry(svc, request).names() == sorted(allowed_tools("scenario"))
    assert "choose_next_step" not in scenario_registry(svc, request).names()  # routing is the Planner's


def test_only_the_card_tools_are_offered_to_the_model(tmp_path, svc):
    request = ScenarioRequest("rate_change", "B0005", "LN00005")
    _, client = run(tmp_path, svc, request, [call("run_standard_scenarios", loan_id="LN00005"), say("done")])
    assert sorted(t["name"] for t in client.calls[0]["tools"]) == sorted(allowed_tools("scenario"))


@pytest.mark.parametrize("event", ["new_offer", "letter_uploaded", "nonsense"])
def test_an_event_the_scenario_agent_does_not_handle_is_refused(event):
    with pytest.raises(ValueError):
        ScenarioRequest(event, "B0005")


# ---------------------------------------------------------------- DC05: a rate rise
def test_rate_rise_on_dc05_prices_every_option_with_the_engines_figures(tmp_path, svc):
    request = ScenarioRequest("rate_change", "B0005", "LN00005", "my EMI stayed the same after the hike; what are my options?")
    out, client = run(tmp_path, svc, request, [
        call("replan_rate_change", loan_id="LN00005"),
        call("run_standard_scenarios", loan_id="LN00005"),
        say("I priced the options for the rate change and the standard scenarios."),
    ])
    assert out.status == "ready" and out.ready_for_planner
    engine_options = svc.rate_change_options("LN00005")["options"]
    engine_rows = svc.scenario_table("LN00005")["rows"]
    rate = [o for o in out.options if o.source == "replan_rate_change"]
    table = [o for o in out.options if o.source == "run_standard_scenarios"]
    assert len(rate) == len(engine_options) and all(same_as_engine(a, b) for a, b in zip(rate, engine_options))
    assert len(table) == len(engine_rows) and all(same_as_engine(a, b.result) for a, b in zip(table, engine_rows))
    assert table[0].name == "base case" and table[0].change_from_base is None
    assert table[1].change_from_base["interest"] == str(engine_rows[1].interest_change)
    assert {o.loan_id for o in out.options} == {"LN00005"}
    assert any("benchmark" in a.lower() for a in out.assumptions)  # each option's assumption is stated
    assert not hasattr(out, "best") and not hasattr(out.options[0], "recommended")  # choosing is the Planner's job


def test_the_model_sees_only_ids_and_the_tool_results(tmp_path, svc):
    request = ScenarioRequest("rate_change", "B0005", "LN00005")
    _, client = run(tmp_path, svc, request, [call("run_standard_scenarios", loan_id="LN00005"), say("ok")])
    first_user = client.calls[0]["messages"][0]["content"]
    assert "B0005" in first_user and "LN00005" in first_user
    assert "tool_result" in client.everything_sent


# ---------------------------------------------------------------- DC04: a bonus, prepay or invest
BONUS = ScenarioRequest("bonus", "B0004", "LN00004", "I got a bonus: prepay or invest?", amounts=(D(300000),))


def test_bonus_with_the_return_given_compares_prepaying_with_investing(tmp_path, svc):
    svc.give_investment_return("B0004", D(12), "after tax")
    out, _ = run(tmp_path, svc, BONUS, [
        call("replan_part_prepayment", loan_id="LN00004", amount=300000),
        call("compare_prepay_vs_invest", loan_id="LN00004", amount=300000),
        say("Priced both."),
    ])
    assert out.status == "ready"
    comparison = next(r for r in out.tool_results if r["tool"] == "compare_prepay_vs_invest")["result"]
    assert comparison["assumed_return_pct"] == "12" and comparison["return_basis"] == "after tax"
    assert any("12%" in a and "after tax" in a and "given by the person" in a for a in out.assumptions)  # the return is shown, and says whose it is
    plan = svc.part_prepayment("LN00004", D(300000))["plan"]
    names = {o.name: o for o in out.options}
    assert same_as_engine(names["prepay, keep the EMI, finish sooner"], plan.reduce_tenure)
    assert same_as_engine(names["prepay, keep the tenure, lower EMI"], plan.reduce_emi)
    assert names["prepay, keep the EMI, finish sooner"].extra_cost == str(plan.reduce_tenure.extra_cost)  # the charge is shown


def test_bonus_without_the_return_stops_and_asks_and_never_assumes_zero(tmp_path, svc):
    out, client = run(tmp_path, svc, BONUS, [
        call("compare_prepay_vs_invest", loan_id="LN00004", amount=300000),
        say("I need the return you expect from investing."),
    ])
    assert out.status == "needs_information" and not out.ready_for_planner
    assert len(out.needs) == 1 and "return you expect from investing" in out.needs[0][0]
    assert "never assumed" in out.needs[0][1]
    assert not any(r["tool"] == "compare_prepay_vs_invest" for r in out.tool_results)  # no comparison with a made-up return
    assert not any("0%" in a for a in out.assumptions)


def test_if_the_model_gives_up_after_the_refusal_the_agent_still_stops_and_asks(tmp_path, svc):
    out, _ = run(tmp_path, svc, BONUS, [
        call("replan_part_prepayment", loan_id="LN00004", amount=300000),
        call("compare_prepay_vs_invest", loan_id="LN00004", amount=300000),
        say("Here are the prepayment options."),  # the model "forgets" to ask
    ])
    assert out.status == "needs_information" and not out.ready_for_planner  # code, not the model, decides that it must stop


# ---------------------------------------------------------------- an income drop
def test_income_drop_is_priced_from_the_income_the_person_gave(tmp_path, svc):
    request = ScenarioRequest("income_change", "B0007", question="my income dropped", new_monthly_income=D(150000))
    out, _ = run(tmp_path, svc, request, [call("replan_income_change", borrower_id="B0007", new_monthly_income=150000), say("Priced.")])
    assert out.status == "ready"
    plan = svc.income_change("B0007", D(150000))["plan"]
    stretch = [o for o in out.options if o.name == "stretch to the maximum tenure"]
    assert [o.loan_id for o in stretch] == [l for l, _, _ in plan.stretch_options]
    assert all(same_as_engine(o, s) for o, (_, _, s) in zip(stretch, plan.stretch_options))
    raw = next(r for r in out.tool_results if r["tool"] == "replan_income_change")["result"]
    assert raw["plan"]["after"]["status"] == plan.after.status  # the affordability before and after travel with the options


def test_a_different_income_than_the_person_gave_is_refused(tmp_path, svc):
    request = ScenarioRequest("income_change", "B0007", new_monthly_income=D(150000))
    out, _ = run(tmp_path, svc, request, [
        call("replan_income_change", borrower_id="B0007", new_monthly_income=100000),
        call("replan_income_change", borrower_id="B0007", new_monthly_income=150000),
        say("ok"),
    ])
    assert out.status == "ready" and out.failed and "not the income the person gave" in out.failed[0][1]
    assert len([r for r in out.tool_results if r["tool"] == "replan_income_change"]) == 1


def test_no_income_given_means_ask(tmp_path, svc):
    request = ScenarioRequest("income_change", "B0007")
    out, _ = run(tmp_path, svc, request, [call("replan_income_change", borrower_id="B0007", new_monthly_income=150000), say("I need your new income.")])
    assert out.status == "needs_information" and "new monthly income" in out.needs[0][0]


# ---------------------------------------------------------------- a failing scenario is recorded, the rest carry on
def test_a_prepayment_inside_the_lock_in_is_recorded_and_the_rest_carry_on(tmp_path, svc):
    request = ScenarioRequest("borrower_question", "B0009", "LN00011", "what if I prepay 50000?", amounts=(D(50000),))
    out, _ = run(tmp_path, svc, request, [
        call("replan_part_prepayment", loan_id="LN00011", amount=50000),
        call("run_standard_scenarios", loan_id="LN00011"),
        say("The prepayment was refused; the standard scenarios are priced."),
    ])
    assert out.status == "ready" and out.ready_for_planner
    assert out.failed and out.failed[0][0] == "replan_part_prepayment" and "lock-in" in out.failed[0][1]  # shown, not hidden
    assert all(o.source == "run_standard_scenarios" for o in out.options)


def test_a_scenario_row_that_fails_is_a_failure_not_an_option():
    result = {"loan_id": "LN1", "rows": [
        {"result": {"name": "base case", "emi": "100", "months": 10, "end_date": "2027-01-05", "total_interest": "5", "emi_raised": False, "affordability_status": None, "error": None},
         "emi_change": "0", "months_change": 0, "interest_change": "0"},
        {"result": {"name": "benchmark +0.50 points", "emi": "0", "months": 0, "end_date": "2026-12-11", "total_interest": "0", "emi_raised": False, "affordability_status": None, "error": "the EMI does not cover the interest"},
         "emi_change": "0", "months_change": 0, "interest_change": "0"}]}
    options, failed = _options_in("run_standard_scenarios", result)
    assert [o.name for o in options] == ["base case"]
    assert failed == [("benchmark +0.50 points", "the EMI does not cover the interest")]


# ---------------------------------------------------------------- stops that end in a hand-over
def test_a_failed_base_case_hands_over_with_a_checkpoint(tmp_path, svc, monkeypatch):
    def broken(loan_id):
        raise ValueError("the base case fails: the EMI of 1 does not cover the interest (negative amortisation, R3): hand over")
    monkeypatch.setattr(svc, "scenario_table", broken)
    request = ScenarioRequest("rate_change", "B0005", "LN00005")
    rt, _, log = make(tmp_path, svc, request, [call("run_standard_scenarios", loan_id="LN00005"), say("It failed.")])
    out = run_or_hand_over(request, svc, rt, "run-hand", Store(tmp_path / "store"), log)
    assert out.status == "handed_over" and out.handover and not out.options
    assert "negative amortisation" in out.handover.reason and out.handover.checkpoint_id
    assert Store(tmp_path / "store").last_checkpoint("run-hand")["state"]["stopped"] is True


def test_an_emi_too_low_to_repay_the_loan_hands_over(tmp_path, svc, monkeypatch):
    def too_low(*a, **k):
        raise ValueError("the EMI of 1 does not cover the interest of 5 in month 1; the balance would grow (negative amortisation, R3): hand over")
    monkeypatch.setattr(svc, "rate_change_options", too_low)
    request = ScenarioRequest("rate_change", "B0005", "LN00005")
    rt, _, log = make(tmp_path, svc, request, [call("replan_rate_change", loan_id="LN00005"), say("x")])
    out = run_or_hand_over(request, svc, rt, "run-neg", Store(tmp_path / "store"), log)
    assert out.status == "handed_over"


def test_the_cost_cap_hands_over(tmp_path, svc):
    request = ScenarioRequest("rate_change", "B0005", "LN00005")
    rt, _, log = make(tmp_path, svc, request, [call("run_standard_scenarios", loan_id="LN00005"), say("x")], cap=D("0.00001"))
    out = run_or_hand_over(request, svc, rt, "run-cap", Store(tmp_path / "store"), log)
    assert out.status == "handed_over" and "cost cap" in out.handover.reason


def test_an_agent_that_prices_nothing_hands_over(tmp_path, svc):
    request = ScenarioRequest("rate_change", "B0005", "LN00005")
    rt, _, log = make(tmp_path, svc, request, [say("I have nothing to add.")])
    out = run_or_hand_over(request, svc, rt, "run-none", Store(tmp_path / "store"), log)
    assert out.status == "handed_over" and "no option could be priced" in out.handover.reason


# ---------------------------------------------------------------- the person's values and the borrower's own loans
def test_another_borrowers_loan_is_refused(tmp_path, svc):
    request = ScenarioRequest("rate_change", "B0005", "LN00005")
    out, _ = run(tmp_path, svc, request, [call("run_standard_scenarios", loan_id="LN00004"), call("run_standard_scenarios", loan_id="LN00005"), say("ok")])
    assert out.failed and "not a loan of borrower B0005" in out.failed[0][1]
    assert {o.loan_id for o in out.options} == {"LN00005"}


def test_a_request_for_a_loan_that_is_not_the_borrowers_is_refused_up_front(tmp_path, svc):
    request = ScenarioRequest("rate_change", "B0005", "LN00004")
    rt, _, _ = make(tmp_path, svc, request, [say("x")])
    with pytest.raises(ValueError):
        run_scenario_agent(request, svc, rt, "r")


def test_an_amount_the_person_did_not_give_is_refused(tmp_path, svc):
    out, _ = run(tmp_path, svc, BONUS, [
        call("replan_part_prepayment", loan_id="LN00004", amount=250000),
        call("replan_part_prepayment", loan_id="LN00004", amount=300000),
        say("ok"),
    ])
    assert out.status == "ready" and "is not an amount the person gave" in out.failed[0][1]
    assert len([r for r in out.tool_results if r["tool"] == "replan_part_prepayment"]) == 1


def test_no_amount_given_means_ask_not_pick(tmp_path, svc):
    request = ScenarioRequest("bonus", "B0004", "LN00004", "I got a bonus")
    out, _ = run(tmp_path, svc, request, [call("replan_part_prepayment", loan_id="LN00004", amount=300000), say("How much was the bonus?")])
    assert out.status == "needs_information" and "amount the person wants to prepay or invest" in out.needs[0][0]


def test_a_fixed_rate_is_only_priced_if_the_person_gave_it(tmp_path, svc):
    request = ScenarioRequest("rate_change", "B0005", "LN00005")
    out, _ = run(tmp_path, svc, request, [
        call("replan_rate_change", loan_id="LN00005", fixed_rate_pct=9.5),
        call("replan_rate_change", loan_id="LN00005"),
        say("ok"),
    ])
    assert "can only be priced if the person gave it" in out.failed[0][1]
    assert not any("fixed" in o.name for o in out.options)
    given = ScenarioRequest("rate_change", "B0005", "LN00005", fixed_rate_pct=D("9.5"))
    out2, _ = run(tmp_path, LoanPilotService(), given, [call("replan_rate_change", loan_id="LN00005", fixed_rate_pct=9.5), say("ok")])
    assert any(o.name == "switch to fixed 9.5%" for o in out2.options)


def test_repeating_the_same_call_does_not_duplicate_options(tmp_path, svc):
    request = ScenarioRequest("rate_change", "B0005", "LN00005")
    out, _ = run(tmp_path, svc, request, [call("run_standard_scenarios", loan_id="LN00005")] * 2 + [say("ok")])
    assert len([o for o in out.options if o.name == "base case"]) == 1


# ---------------------------------------------------------------- the note: no number that is in no tool result
def note_after(tmp_path, svc, note):
    request = ScenarioRequest("rate_change", "B0005", "LN00005")
    out, _ = run(tmp_path, svc, request, [call("replan_rate_change", loan_id="LN00005"), say(note)])
    return out


def test_a_note_with_only_engine_figures_is_kept(tmp_path, svc):
    out = note_after(tmp_path, svc, "Keeping the EMI of 31361.24 leaves 171 months to pay.")
    assert out.note and not out.note_problems and out.status == "ready"


def test_a_note_with_a_made_up_number_is_removed_but_the_options_stay(tmp_path, svc):
    out = note_after(tmp_path, svc, "You would save ₹99,999 a year.")
    assert out.note == "" and out.note_problems and "99,999" in out.note_problems[0]
    assert out.options and out.ready_for_planner  # the engine's table does not depend on the AI's words


def test_a_rounded_figure_is_removed(tmp_path, svc):
    assert note_after(tmp_path, svc, "The EMI stays at ₹31,361.").note == ""  # the engine said 31361.24


def test_a_note_that_is_too_long_is_removed(tmp_path, svc):
    assert note_after(tmp_path, svc, "word " * 400).note_problems


# ---------------------------------------------------------------- the trace and the log
def test_every_step_is_logged_and_the_cost_counted(tmp_path, svc):
    request = ScenarioRequest("rate_change", "B0005", "LN00005")
    out, _ = run(tmp_path, svc, request, [call("run_standard_scenarios", loan_id="LN00005"), say("ok")])
    entries = RunLog(tmp_path / "log.jsonl", KnownPersonalData()).entries("run-1")
    assert any(e["skill"] == "run_standard_scenarios" and e["status"] == "ok" for e in entries)
    assert out.cost > 0
    json.dumps([e for e in entries])  # the log is readable back


# ---------------------------------------------------------------- "done when": every option equals the engine's
def test_the_eight_demo_cases_and_a_spread_of_loans_equal_the_engines_figures():
    from loanpilot.agents.scenario.scenario_eval import DEMO, run
    svc = LoanPilotService()
    sample = list(DEMO.values()) + [l for i, l in enumerate(svc.loans) if i % 25 == 0 and int(Decimal(svc.loans[l]["outstanding_principal_inr"])) > 0]
    r = run(sample)
    assert r["problems"] == [] and r["expected"] == r["built"] and r["expected"] > 0
