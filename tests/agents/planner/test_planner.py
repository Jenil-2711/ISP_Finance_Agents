"""The Planner (plan item 4.3), tested on the fake client: the Scenario agent prices (scripted), the Planner recommends (scripted).

A good test checks outside behaviour: given these priced options and this scripted model, this recommendation, this refusal,
or this hand-over comes out. The expected answers come from separate oracle code here, not from the ranking code under test.
"""

import json
from dataclasses import replace
from decimal import Decimal

import pytest

from loanpilot.agent import Budget, RunLog
from loanpilot.agents.planner import PlannerRequest, start_planner
from loanpilot.agents.planner.planner import numbers_in
from loanpilot.agents.scenario import ScenarioRequest, run_scenario_agent, scenario_runtime
from loanpilot.engine.affordability import FLAGGED
from loanpilot.llm import FakeClient, LLMResponse, ToolCall, Usage
from loanpilot.role_cards import allowed_tools
from loanpilot.service import LoanPilotService
from loanpilot.store import KnownPersonalData, Store
from loanpilot.workflow.routing import EXPLAINER, MONITOR, PLANNER, SCENARIO, Route

D = Decimal


@pytest.fixture()
def svc():
    return LoanPilotService()


def call(name, **args):
    return LLMResponse(tool_calls=(ToolCall(f"c-{name}", name, args),), usage=Usage(10, 5), stop_reason="tool_use")


def say(text=""):
    return LLMResponse(text=text, usage=Usage(10, 5))


def rec(decision, option, reasons=("It costs the least over the whole loan.",), **kw):
    return call("record_recommendation", decision_id=decision, option_id=option, reasons=list(reasons), **kw)


def go(step, why="ok"):
    return call("choose_next_step", next_step=step, reason=why)


def route_at_planner(event):
    r = Route(event)
    for s in {"rate_change": (MONITOR, SCENARIO), "bonus": (SCENARIO,), "income_change": (SCENARIO,), "borrower_question": ()}[event]:
        r.choose(s)
    r.choose(PLANNER)
    return r


def priced(svc, request, tmp_path, script):
    """What the Scenario agent hands on."""
    rt = scenario_runtime(FakeClient(script), svc, request, RunLog(tmp_path / "scenario-log.jsonl", KnownPersonalData()), Budget(D(100), D(100)), model="m")
    return run_scenario_agent(request, svc, rt, "scen")


def plan(tmp_path, svc, request, script, route=None, cap=D(100)):
    client = FakeClient(script)
    log = RunLog(tmp_path / "log.jsonl", KnownPersonalData())
    route = route or route_at_planner(request.event_type)
    session = start_planner(client, svc, request, route, log, Budget(cap, cap), model="m")
    return session, client, log, route


def cheapest(options):
    """The oracle: lowest interest plus charges among the options the engine does not flag."""
    ok = [o for o in options if o.affordability not in FLAGGED]
    return min(ok, key=lambda o: (o.total_interest + o.extra_cost, o.emi))


# ---------------------------------------------------------------- the tools
def test_the_planner_gets_exactly_the_tools_on_its_role_card(tmp_path, svc):
    session, client, *_ = plan(tmp_path, svc, PlannerRequest("borrower_question", "B0007"), [go("handover"), say("x")])
    assert session.runtime.registry.names() == sorted(allowed_tools("planner"))
    assert "run_standard_scenarios" not in session.runtime.registry.names()  # pricing is the Scenario agent's job


# ---------------------------------------------------------------- DC05: a rate rise
def dc05(svc, tmp_path):
    request = ScenarioRequest("rate_change", "B0005", "LN00005")
    return request, priced(svc, request, tmp_path, [call("replan_rate_change", loan_id="LN00005"), call("run_standard_scenarios", loan_id="LN00005"), say("priced")])


def test_dc05_recommends_the_engines_first_choice_and_goes_on_to_the_explainer(tmp_path, svc):
    _, scenario = dc05(svc, tmp_path)
    req = PlannerRequest("rate_change", "B0005", "LN00005", scenario=scenario)
    best = cheapest(svc.rate_change_options("LN00005")["options"])
    session, client, *_ = plan(tmp_path, svc, req, [rec("d1", "d1.2", reasons=("Raising the EMI ends the loan sooner and costs the least interest.",)), go(EXPLAINER), say("done")])
    out = session.run("p1")
    assert out.status == "ready" and out.ready_for_explainer and out.next_step == EXPLAINER
    (r,) = out.recommendations
    assert r.option.label == best.name == "keep the end date, raise the EMI"
    assert r.option.figures["total_interest"] == str(best.total_interest) and r.option.figures["emi"] == str(best.emi)
    assert r.engine_order[0] == r.recommended and len(r.decision.candidates) == len(svc.rate_change_options("LN00005")["options"])
    assert out.goal_note and "lowest total cost" in out.goal_note  # no goal given: the default is used and said so
    assert any("benchmark" in a.lower() for a in out.assumptions)  # the Scenario agent's assumptions travel on
    assert any(t["tool"] == "run_standard_scenarios" for t in out.tool_results)  # the stress tests travel on, but are not choices


def test_the_stress_tests_are_never_a_decision(tmp_path, svc):
    _, scenario = dc05(svc, tmp_path)
    session, *_ = plan(tmp_path, svc, PlannerRequest("rate_change", "B0005", "LN00005", scenario=scenario), [say()])
    session._decisions_from(scenario)
    assert [d.title for d in session.book.decisions] == ["Options after the rate change on LN00005"]  # no "benchmark +0.50 points" decision


def test_the_model_is_shown_the_ids_and_the_engines_ranking(tmp_path, svc):
    _, scenario = dc05(svc, tmp_path)
    session, client, *_ = plan(tmp_path, svc, PlannerRequest("rate_change", "B0005", "LN00005", scenario=scenario), [rec("d1", "d1.2"), go(EXPLAINER), say("x")])
    session.run("p2")
    first = client.calls[0]["messages"][0]["content"]
    assert "engine_ranking_best_first" in first and '"d1.2", "d1.3", "d1.1"' in first and "option_id" in first
    assert sorted(t["name"] for t in client.calls[0]["tools"]) == sorted(allowed_tools("planner"))


def test_a_stated_goal_changes_the_engines_choice_and_the_note(tmp_path, svc):
    _, scenario = dc05(svc, tmp_path)
    req = PlannerRequest("rate_change", "B0005", "LN00005", goal="lowest EMI", scenario=scenario)
    options = svc.rate_change_options("LN00005")["options"]
    lowest_emi = min(options, key=lambda o: o.emi)
    session, *_ = plan(tmp_path, svc, req, [rec("d1", "d1.1", reasons=("It keeps the EMI lowest.",)), go(EXPLAINER), say()])
    out = session.run("p3")
    assert out.recommendations[0].option.label == lowest_emi.name and out.goal == "lowest EMI" and out.goal_note == ""


# ---------------------------------------------------------------- the engine's ranking is enforced
def run_with(tmp_path, svc, picks):
    _, scenario = dc05(svc, tmp_path)
    req = PlannerRequest("rate_change", "B0005", "LN00005", scenario=scenario)
    session, client, *_ = plan(tmp_path, svc, req, [*picks, rec("d1", "d1.2"), go(EXPLAINER), say()])
    return session.run("p"), client


def error_text(client, n=1):
    block = client.calls[n]["messages"][-1]["content"][0]
    assert block.get("is_error")
    return block["content"]


def test_an_option_that_was_not_priced_cannot_be_named(tmp_path, svc):
    out, client = run_with(tmp_path, svc, [rec("d1", "d1.9")])
    assert "is not an option of d1" in error_text(client) and out.status == "ready"


def test_an_option_that_is_not_the_engines_first_choice_is_refused(tmp_path, svc):
    out, client = run_with(tmp_path, svc, [rec("d1", "d1.1")])
    assert "ranks keep the end date, raise the EMI (d1.2) first" in error_text(client)
    assert out.recommendations[0].recommended == "d1.2"


def test_an_unknown_decision_and_a_second_recommendation_are_refused(tmp_path, svc):
    _, client = run_with(tmp_path, svc, [rec("d7", "d7.1")])
    assert "there is no decision d7" in error_text(client)
    _, scenario = dc05(svc, tmp_path)
    session, client, *_ = plan(tmp_path, svc, PlannerRequest("rate_change", "B0005", "LN00005", scenario=scenario), [rec("d1", "d1.2"), rec("d1", "d1.2"), go(EXPLAINER), say()])
    session.run("p")
    assert "already has a recommendation" in error_text(client, 2)


BYPASSES = [  # every one of these got past the old figure check; none may get past the words-only rule
    "It saves twenty thousand.", "It saves about forty thousand in interest.", "Saves a million rupees.", "Saves ₹½ lakh.", "It ends 5k sooner.", "costs 1e5 less",
    "It is 10 times cheaper", "cuts interest by half", "You would save ₹99,999 a year.", "The EMI is ₹38,367 over 119 months.", "It costs ₹2320968.92 in interest.",
    "Interest is 100% lower.", "It is nine months shorter.", "it saves one lakh", "twice as fast", "It ends 7\u200b7 months sooner.", "saves ⅓ of it", "It saves १२ thousand",
]


@pytest.mark.parametrize("text", BYPASSES)
def test_no_number_in_any_form_gets_into_a_reason(tmp_path, svc, text):
    assert numbers_in(text)
    _, client = run_with(tmp_path, svc, [rec("d1", "d1.2", reasons=(text,))])
    assert "words only" in error_text(client)


@pytest.mark.parametrize("text", ["Raising the EMI ends the loan sooner and costs the least interest.", "It is the cheapest over the whole loan, but the monthly payment is higher.",
                                  "If the benchmark falls, keeping the current EMI may become the better choice."])
def test_reasons_in_plain_words_are_accepted(text):
    assert numbers_in(text) == []


def test_the_word_one_is_refused_too_because_it_is_a_number_word():
    assert numbers_in("No one option is a sure thing.") == ["one"]  # strict on purpose: a refused reason is rewritten in one more step


@pytest.mark.parametrize("reasons, message", [((), "give 1 to 5 reasons"), (("a",) * 6, "give 1 to 5 reasons"), (("",), "give 1 to 5 reasons"), (("x" * 401,), "give 1 to 5 reasons")])
def test_reasons_must_be_one_to_five_short_sentences(tmp_path, svc, reasons, message):
    _, client = run_with(tmp_path, svc, [rec("d1", "d1.2", reasons=reasons)])
    assert message in error_text(client)


def test_what_would_change_it_is_in_words_only_too(tmp_path, svc):
    _, client = run_with(tmp_path, svc, [rec("d1", "d1.2", would_change_if=["If the rate fell by 7 points."])])
    assert "words only" in error_text(client)
    _, client = run_with(tmp_path, svc, [rec("d1", "d1.2", would_change_if=["A change in the benchmark."] * 6)])
    assert "at most 5 things that would change it" in error_text(client)


def test_the_engines_figures_are_shown_by_code_beside_the_words(tmp_path, svc):
    _, scenario = dc05(svc, tmp_path)
    o = svc.rate_change_options("LN00005")["options"][1]
    session, *_ = plan(tmp_path, svc, PlannerRequest("rate_change", "B0005", "LN00005", scenario=scenario),
                       [rec("d1", "d1.2", reasons=("Raising the EMI ends the loan sooner and costs the least interest.",)), go(EXPLAINER), say()])
    out = session.run("p")
    f = out.recommendations[0].figures
    assert (f["option"], f["emi"], f["months"], f["end_date"], f["total_interest"]) == (o.name, str(o.emi), str(o.months), str(o.end_date), str(o.total_interest))
    assert f["total_cost"] == str(o.total_interest + o.extra_cost)  # the engine's own total, not the AI's


# ---------------------------------------------------------------- flagged options and "no option is affordable"
def flag(svc, monkeypatch, statuses):
    original = svc.rate_change_options

    def flagged(loan_id, *a, **k):
        r = original(loan_id, *a, **k)
        return {**r, "options": tuple(replace(o, affordability=s) for o, s in zip(r["options"], statuses))}
    monkeypatch.setattr(svc, "rate_change_options", flagged)


def test_a_flagged_option_is_never_recommended_even_if_it_is_cheapest(tmp_path, svc, monkeypatch):
    flag(svc, monkeypatch, ["ok", "not affordable", "ok"])  # d1.2 (the cheapest) is flagged
    _, scenario = dc05(svc, tmp_path)
    session, client, *_ = plan(tmp_path, svc, PlannerRequest("rate_change", "B0005", "LN00005", scenario=scenario),
                               [rec("d1", "d1.2"), rec("d1", "d1.3"), go(EXPLAINER), say()])
    out = session.run("p")
    assert "cannot be recommended: the engine marks it not affordable" in error_text(client)
    assert out.recommendations[0].option.label == "a mix: EMI halfway"  # the best the engine does not flag
    assert ("keep the end date, raise the EMI", "the engine marks it not affordable") in out.recommendations[0].decision.blocked


@pytest.mark.parametrize("status", ["not affordable", "stretched"])
def test_when_every_option_is_flagged_it_hands_over_without_asking_the_model(tmp_path, svc, monkeypatch, status):
    flag(svc, monkeypatch, [status] * 3)
    _, scenario = dc05(svc, tmp_path)
    session, client, log, _ = plan(tmp_path, svc, PlannerRequest("rate_change", "B0005", "LN00005", scenario=scenario), [say()])
    out = session.run_or_hand_over("p-none", Store(tmp_path / "store"), log)
    assert out.status == "handed_over" and "no option is affordable" in out.handover.reason and out.handover.checkpoint_id
    assert client.calls == []  # no AI was needed to see that


# ---------------------------------------------------------------- DC04: a bonus
def test_dc04_bonus_recommends_the_engines_first_choice_and_carries_the_prepay_or_invest_comparison(tmp_path, svc):
    svc.give_investment_return("B0004", D(12), "after tax")
    sreq = ScenarioRequest("bonus", "B0004", "LN00004", amounts=(D(300000),))
    scenario = priced(svc, sreq, tmp_path, [call("replan_part_prepayment", loan_id="LN00004", amount=300000), call("compare_prepay_vs_invest", loan_id="LN00004", amount=300000), say("priced")])
    plan_ = svc.part_prepayment("LN00004", D(300000))["plan"]
    best = cheapest([plan_.no_prepayment, plan_.reduce_tenure, plan_.reduce_emi])
    session, *_ = plan(tmp_path, svc, PlannerRequest("bonus", "B0004", "LN00004", amounts=(D(300000),), scenario=scenario), [rec("d1", "d1.2"), go(EXPLAINER), say()])
    out = session.run("p")
    assert out.recommendations[0].option.label == best.name == "prepay, keep the EMI, finish sooner"
    comparison = next(t for t in out.tool_results if t["tool"] == "compare_prepay_vs_invest")["result"]
    assert comparison["assumed_return_pct"] == "12"  # the person's own assumption travels on, unchanged, for the person to weigh
    assert any("12%" in a and "after tax" in a for a in out.assumptions)


# ---------------------------------------------------------------- DC03: prepaying a fixed loan with a charge
def test_dc03_shows_the_prepayment_charge_in_the_option_it_recommends(tmp_path, svc):
    sreq = ScenarioRequest("borrower_question", "B0003", "LN00003", "what if I prepay 1 lakh?", amounts=(D(100000),))
    scenario = priced(svc, sreq, tmp_path, [call("replan_part_prepayment", loan_id="LN00003", amount=100000), say("priced")])
    plan_ = svc.part_prepayment("LN00003", D(100000))["plan"]
    best = cheapest([plan_.no_prepayment, plan_.reduce_tenure, plan_.reduce_emi])
    charge = plan_.reduce_tenure.extra_cost
    reasons = ("Even after the prepayment charge it costs less over the whole loan.",)
    session, *_ = plan(tmp_path, svc, PlannerRequest("borrower_question", "B0003", "LN00003", amounts=(D(100000),), scenario=scenario), [rec("d1", "d1.2", reasons=reasons), go(EXPLAINER), say()])
    out = session.run("p")
    assert out.recommendations[0].option.label == best.name and out.recommendations[0].option.figures["extra_cost"] == str(charge) and charge > 0


# ---------------------------------------------------------------- DC08: a rule breach is flagged, not hidden
def test_dc08_flags_the_contract_charge_the_rules_do_not_allow(tmp_path, svc):
    sreq = ScenarioRequest("borrower_question", "B0008", "LN00010", amounts=(D(200000),))
    scenario = priced(svc, sreq, tmp_path, [call("replan_part_prepayment", loan_id="LN00010", amount=200000), say("priced")])
    session, *_ = plan(tmp_path, svc, PlannerRequest("borrower_question", "B0008", "LN00010", amounts=(D(200000),), scenario=scenario), [rec("d1", "d1.2"), go(EXPLAINER), say()])
    out = session.run("p")
    assert out.recommendations[0].option.figures["extra_cost"] in ("0", "0.00")  # priced with the charge the rules allow: none
    assert any("LN00010" in n and "R5" in n and "not a legal finding" in n for n in out.rule_notes)


# ---------------------------------------------------------------- DC07: which loan first
def test_dc07_puts_the_20_45_percent_personal_loan_first_and_refuses_any_other_order(tmp_path, svc):
    req = PlannerRequest("borrower_question", "B0007", question="which loan should I pay first?", amounts=(D(300000),))
    expected = svc.prepayment_priority("B0007", D(300000))["ranked"]
    session, client, *_ = plan(tmp_path, svc, req, [
        call("prioritise_prepayment", borrower_id="B0007", amount=300000),
        rec("d1", "d1.2"),  # the home loan: the engine ranks it second
        rec("d1", "d1.1", reasons=("Paying it down returns the most each year after its charge.",)),
        go(EXPLAINER), say()])
    out = session.run("p-dc07")
    assert expected[0].loan_id == "LN00009"
    assert "ranks put the money into LN00009 (d1.1) first" in error_text(client, 2)
    r = out.recommendations[0]
    assert r.option.label == "put the money into LN00009" and r.option.loan_id == "LN00009" and r.option.figures["return_pct"] == str(expected[0].return_pct)
    assert [c.loan_id for c in r.decision.candidates] == [c.loan_id for c in expected]  # the engine's order, not the AI's
    assert out.status == "ready"


def test_the_loan_order_question_needs_an_amount_the_person_gave(tmp_path, svc):
    req = PlannerRequest("borrower_question", "B0007", question="which loan first?")  # no amount given
    session, *_ = plan(tmp_path, svc, req, [call("prioritise_prepayment", borrower_id="B0007", amount=300000), say("How much do you have?")])
    out = session.run("p")
    assert out.status == "needs_information" and "amount the person wants to prepay" in out.needs[0][0] and not out.recommendations


def test_the_planner_cannot_pick_the_amount(tmp_path, svc):
    req = PlannerRequest("borrower_question", "B0007", amounts=(D(300000),))
    session, client, *_ = plan(tmp_path, svc, req, [call("prioritise_prepayment", borrower_id="B0007", amount=250000), say("x")])
    with pytest.raises(Exception) as e:
        session.run("p")
    assert "is not an amount the person gave" in error_text(client) and "nothing to recommend" in str(e.value)


# ---------------------------------------------------------------- income changes
def income_drop(tmp_path, svc, income):
    sreq = ScenarioRequest("income_change", "B0007", new_monthly_income=D(income))
    scenario = priced(svc, sreq, tmp_path, [call("replan_income_change", borrower_id="B0007", new_monthly_income=income), say("priced")])
    return svc.income_change("B0007", D(income))["plan"], PlannerRequest("income_change", "B0007", scenario=scenario)


def test_an_income_drop_keeps_the_emis_when_the_engine_says_they_are_still_fine(tmp_path, svc):
    plan_, req = income_drop(tmp_path, svc, 200000)
    assert (plan_.after.status, plan_.after_stretching_all.status) == ("ok", "ok")  # precondition: the engine finds keeping fine
    session, client, *_ = plan(tmp_path, svc, req, [rec("d1", "d1.2"), rec("d1", "d1.1"), go(EXPLAINER), say()])
    out = session.run("p")
    assert "ranks keep every EMI as it is (d1.1) first" in error_text(client)  # stretching costs more interest and is not needed
    assert out.recommendations[0].option.label == "keep every EMI as it is" and out.recommendations[0].option.affordability == "ok"


def test_an_income_drop_that_makes_keeping_unaffordable_recommends_stretching(tmp_path, svc):
    plan_, req = income_drop(tmp_path, svc, 165000)
    assert plan_.after.status == "not affordable" and plan_.after_stretching_all.status == "ok"  # precondition
    session, client, *_ = plan(tmp_path, svc, req, [rec("d1", "d1.1"), rec("d1", "d1.2"), go(EXPLAINER), say()])
    out = session.run("p")
    assert "cannot be recommended: the engine marks it not affordable" in error_text(client)
    assert out.recommendations[0].option.label == "stretch every loan to its longest allowed tenure"
    assert ("keep every EMI as it is", "the engine marks it not affordable") in out.recommendations[0].decision.blocked


def test_an_income_drop_where_nothing_is_affordable_hands_over(tmp_path, svc):
    plan_, req = income_drop(tmp_path, svc, 150000)
    assert plan_.after.status in FLAGGED and plan_.after_stretching_all.status in FLAGGED  # precondition
    session, client, log, _ = plan(tmp_path, svc, req, [say()])
    out = session.run_or_hand_over("p", Store(tmp_path / "store"), log)
    assert out.status == "handed_over" and "no option is affordable" in out.handover.reason and client.calls == []


def test_an_income_rise_gets_one_decision_per_loan(tmp_path, svc):
    sreq = ScenarioRequest("income_change", "B0007", new_monthly_income=D(320000))
    scenario = priced(svc, sreq, tmp_path, [call("replan_income_change", borrower_id="B0007", new_monthly_income=320000), say("priced")])
    session, *_ = plan(tmp_path, svc, PlannerRequest("income_change", "B0007", scenario=scenario), [say()])
    session._decisions_from(scenario)
    loans = sorted(l for l in svc.positions_of("B0007"))
    assert [d.loan_id for d in session.book.decisions] == loans and all(d.kind == "options" for d in session.book.decisions)


# ---------------------------------------------------------------- the route
def planner_script(*steps):
    return [rec("d1", "d1.2"), *steps, say()]


def run_route(tmp_path, svc, steps):
    _, scenario = dc05(svc, tmp_path)
    session, client, log, route = plan(tmp_path, svc, PlannerRequest("rate_change", "B0005", "LN00005", scenario=scenario), planner_script(*steps))
    return session.run_or_hand_over("p", Store(tmp_path / "store"), log), client, route


def test_the_planner_cannot_choose_the_persons_approval_and_is_told_why(tmp_path, svc):
    out, client, route = run_route(tmp_path, svc, [go("approval"), go(EXPLAINER)])
    result = json.loads(client.calls[2]["messages"][-1]["content"][0]["content"])
    assert result["accepted"] is False and "approval" not in result["allowed"] and route.refusals == 1
    assert out.status == "ready" and out.next_step == EXPLAINER


def test_asking_for_more_options_sends_the_case_back_to_scenario(tmp_path, svc):
    out, _, route = run_route(tmp_path, svc, [go(SCENARIO, "the person wants a fixed rate priced")])
    assert out.status == "wants_more_options" and out.next_step == SCENARIO and out.recommendations and not out.ready_for_explainer


def test_choosing_the_handover_step_hands_over_with_the_planners_words(tmp_path, svc):
    out, *_ = run_route(tmp_path, svc, [go("handover", "x")])
    assert out.status == "handed_over" and "chose to hand over" in out.handover.reason


def test_a_planner_that_never_chooses_a_next_step_is_not_ready_for_the_explainer(tmp_path, svc):
    out, *_ = run_route(tmp_path, svc, [])
    assert out.status == "ready" and out.next_step is None and not out.ready_for_explainer


def test_the_planner_runs_only_at_the_planner_step(tmp_path, svc):
    session, *_ = plan(tmp_path, svc, PlannerRequest("rate_change", "B0005", "LN00005"), [say()], route=Route("rate_change"))
    with pytest.raises(ValueError):
        session.run("p")


# ---------------------------------------------------------------- stops
def test_a_scenario_outcome_that_still_needs_the_person_passes_the_question_on_without_calling_the_model(tmp_path, svc):
    sreq = ScenarioRequest("bonus", "B0004", "LN00004", amounts=(D(300000),))  # no investment return given
    scenario = priced(svc, sreq, tmp_path, [call("compare_prepay_vs_invest", loan_id="LN00004", amount=300000), say("I need the return")])
    assert scenario.status == "needs_information"
    session, client, *_ = plan(tmp_path, svc, PlannerRequest("bonus", "B0004", "LN00004", scenario=scenario), [say()])
    out = session.run("p")
    assert out.status == "needs_information" and out.needs == scenario.needs and client.calls == []


def test_a_scenario_outcome_that_priced_nothing_hands_over(tmp_path, svc):
    from loanpilot.agents.scenario import ScenarioOutcome
    session, client, log, _ = plan(tmp_path, svc, PlannerRequest("rate_change", "B0005", "LN00005", scenario=ScenarioOutcome(status="handed_over")), [say()])
    assert session.run_or_hand_over("p", Store(tmp_path / "store"), log).status == "handed_over"


def test_a_decision_with_no_recommendation_hands_over_never_a_default(tmp_path, svc):
    _, scenario = dc05(svc, tmp_path)
    session, _, log, _ = plan(tmp_path, svc, PlannerRequest("rate_change", "B0005", "LN00005", scenario=scenario), [go(EXPLAINER), say("done")])
    out = session.run_or_hand_over("p", Store(tmp_path / "store"), log)
    assert out.status == "handed_over" and "did not recommend an option" in out.handover.reason and not out.recommendations


def test_the_cost_cap_hands_over(tmp_path, svc):
    _, scenario = dc05(svc, tmp_path)
    session, _, log, _ = plan(tmp_path, svc, PlannerRequest("rate_change", "B0005", "LN00005", scenario=scenario), planner_script(go(EXPLAINER)), cap=D("0.00001"))
    out = session.run_or_hand_over("p", Store(tmp_path / "store"), log)
    assert out.status == "handed_over" and "cost cap" in out.handover.reason


def test_another_borrowers_loan_is_refused(tmp_path, svc):
    _, scenario = dc05(svc, tmp_path)
    session, client, *_ = plan(tmp_path, svc, PlannerRequest("rate_change", "B0005", "LN00005", scenario=scenario),
                               [call("get_loan_overview", loan_id="LN00004"), rec("d1", "d1.2"), go(EXPLAINER), say()])
    out = session.run("p")
    assert "not a loan of borrower B0005" in error_text(client) and out.failed and out.status == "ready"


def test_a_request_for_an_event_the_planner_does_not_handle_is_refused():
    with pytest.raises(ValueError):
        PlannerRequest("new_offer", "B0001")
    with pytest.raises(ValueError):
        PlannerRequest("rate_change", "B0005", goal="highest return")


def test_a_loan_that_is_not_the_borrowers_is_refused_up_front(tmp_path, svc):
    with pytest.raises(ValueError):
        plan(tmp_path, svc, PlannerRequest("rate_change", "B0005", "LN00004"), [say()])


def test_every_step_is_logged_and_the_cost_counted(tmp_path, svc):
    _, scenario = dc05(svc, tmp_path)
    session, _, log, _ = plan(tmp_path, svc, PlannerRequest("rate_change", "B0005", "LN00005", scenario=scenario), planner_script(go(EXPLAINER)))
    out = session.run("p-log")
    entries = log.entries("p-log")
    assert any(e["skill"] == "record_recommendation" and e["status"] == "ok" for e in entries) and out.cost > 0



# ---------------------------------------------------------------- the independent review's findings (18 Dec)
def test_the_planner_cannot_walk_the_route_past_its_own_step(tmp_path, svc):
    out, client, route = run_route(tmp_path, svc, [go(EXPLAINER), go("number_check"), go(EXPLAINER)])
    assert route.steps[-2:] == ["planner", "explainer"] and "number_check" not in route.steps  # the Explainer and the number check never ran, so they are not recorded
    result = json.loads(client.calls[3]["messages"][-1]["content"][0]["content"])
    assert result["accepted"] is False and "already explainer" in result["why"]
    assert out.next_step == EXPLAINER and out.ready_for_explainer


def test_options_priced_for_another_borrower_are_never_planned_on(tmp_path, svc):
    _, scenario = dc05(svc, tmp_path)  # priced for B0005 / LN00005
    session, client, log, _ = plan(tmp_path, svc, PlannerRequest("rate_change", "B0007", "LN00009", scenario=scenario), [say()])
    out = session.run_or_hand_over("p", Store(tmp_path / "store"), log)
    assert out.status == "handed_over" and "for borrower B0005, not B0007" in out.handover.reason and client.calls == []


def test_a_prepayment_bigger_than_the_savings_cannot_be_recommended_but_not_prepaying_still_can(tmp_path, svc):
    sreq = ScenarioRequest("borrower_question", "B0003", "LN00003", amounts=(D(300000),))  # B0003 holds 1,50,000
    scenario = priced(svc, sreq, tmp_path, [call("replan_part_prepayment", loan_id="LN00003", amount=300000), say("done")])
    session, client, *_ = plan(tmp_path, svc, PlannerRequest("borrower_question", "B0003", "LN00003", amounts=(D(300000),), scenario=scenario),
                               [rec("d1", "d1.2"), rec("d1", "d1.1"), go(EXPLAINER), say()])
    out = session.run("p")
    assert "cannot be recommended: the engine marks it not affordable (The amount is more than the liquid savings" in error_text(client)
    (r,) = out.recommendations
    assert r.option.label == "no prepayment" and len(r.decision.blocked) == 2  # the two prepayments are listed as left out, with the reason


def test_a_loan_order_for_more_than_the_savings_hands_over(tmp_path, svc):
    req = PlannerRequest("borrower_question", "B0007", amounts=(D(900000),))  # B0007 holds 8,00,000
    session, client, log, _ = plan(tmp_path, svc, req, [call("prioritise_prepayment", borrower_id="B0007", amount=900000), say("x")])
    out = session.run_or_hand_over("p", Store(tmp_path / "store"), log)
    assert out.status == "handed_over" and "no option is affordable" in out.handover.reason and "liquid savings of ₹800000.00" in out.handover.reason


def test_the_rule_flags_are_kept_for_an_income_drop_too(tmp_path, svc):
    plan_, req = income_drop(tmp_path, svc, 165000)
    session, *_ = plan(tmp_path, svc, req, [say()])
    session._decisions_from(req.scenario)
    assert session._rule_notes() == () or all("LN" in n for n in session._rule_notes())  # B0007's loans carry no breach
    sreq = ScenarioRequest("income_change", "B0008", new_monthly_income=D(100000))  # B0008 holds LN00010, the DC08 loan with the R5 breach
    scenario = priced(svc, sreq, tmp_path, [call("replan_income_change", borrower_id="B0008", new_monthly_income=100000), say("done")])
    s2, *_ = plan(tmp_path, svc, PlannerRequest("income_change", "B0008", scenario=scenario), [say()])
    s2._decisions_from(scenario)
    assert any("LN00010" in n and "R5" in n for n in s2._rule_notes())


def test_the_same_loan_order_question_asked_two_ways_is_one_decision(tmp_path, svc):
    req = PlannerRequest("borrower_question", "B0007", amounts=(D(300000),))
    session, *_ = plan(tmp_path, svc, req, [call("prioritise_prepayment", borrower_id="B0007", amount=300000), call("prioritise_prepayment", borrower_id="B0007", amount=300000.0),
                                            rec("d1", "d1.1"), go(EXPLAINER), say()])
    out = session.run("p")
    assert [d.id for d in session.book.decisions] == ["d1"] and out.status == "ready"
    assert "₹3,00,000" in session.book.decisions[0].title  # the amount is in the title


def test_the_agents_own_refused_attempts_are_not_shown_as_failures(tmp_path, svc):
    out, _ = run_with(tmp_path, svc, [rec("d1", "d1.1"), rec("d1", "d1.9", reasons=("It saves 99999.",))])
    assert out.status == "ready" and out.failed == ()  # the person never sees what the AI tried and was refused


def test_asking_for_more_options_before_recommending_is_allowed(tmp_path, svc):
    _, scenario = dc05(svc, tmp_path)
    session, *_ = plan(tmp_path, svc, PlannerRequest("rate_change", "B0005", "LN00005", scenario=scenario), [go(SCENARIO, "the person wants a fixed rate priced"), say("done")])
    out = session.run("p")
    assert out.status == "wants_more_options" and out.next_step == SCENARIO and out.recommendations == ()


def test_a_hand_over_keeps_what_was_decided_so_far(tmp_path, svc):
    sreq = ScenarioRequest("income_change", "B0007", new_monthly_income=D(320000))  # a rise: one decision per loan
    scenario = priced(svc, sreq, tmp_path, [call("replan_income_change", borrower_id="B0007", new_monthly_income=320000), say("done")])
    session, _, log, _ = plan(tmp_path, svc, PlannerRequest("income_change", "B0007", scenario=scenario), [rec("d1", "d1.4"), go(EXPLAINER), say()])
    out = session.run_or_hand_over("p-state", Store(tmp_path / "store"), log)
    assert out.status == "handed_over" and "did not recommend an option for" in out.handover.reason
    state = Store(tmp_path / "store").last_checkpoint("p-state")["state"]
    assert state["done"] == ["d1"] and state["recorded"]["d1"]["option_id"] == "d1.4" and len(state["decisions"]) == 3


def test_a_session_runs_once_even_when_the_route_never_moved(tmp_path, svc):
    _, scenario = dc05(svc, tmp_path)
    session, *_ = plan(tmp_path, svc, PlannerRequest("rate_change", "B0005", "LN00005", scenario=scenario), planner_script())  # no next step chosen: the route stays at the Planner
    session.run("p")
    assert session.route.current == PLANNER  # so only the run-once guard can stop a second run (which would add every decision again)
    with pytest.raises(ValueError, match="runs once"):
        session.run("p-again")


def test_a_name_in_the_question_is_masked_in_the_hand_over_without_passing_it_twice(tmp_path, svc):
    known = KnownPersonalData(names=("Rohan Mehta",))
    client = FakeClient([say("done")])
    log = RunLog(tmp_path / "log.jsonl", known)
    route = route_at_planner("borrower_question")
    session = start_planner(client, svc, PlannerRequest("borrower_question", "B0007", question="I am Rohan Mehta, what should I do?"), route, log, Budget(D(100), D(100)), known, model="m")
    out = session.run_or_hand_over("p-pii", Store(tmp_path / "store"), log)  # nothing to recommend: a hand-over
    assert out.status == "handed_over"
    assert "Rohan" not in out.handover.asked and "Rohan" not in json.dumps(Store(tmp_path / "store").last_checkpoint("p-pii")) and "Rohan" not in client.everything_sent
