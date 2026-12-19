"""The orchestrator (plan items 5.1 to 5.5): one event to one proposal, approval, kill and resume, a failure at every step.

All of this runs on a scripted stand-in for the AI (`stand_in.py`), offline. It proves the orchestrator joins the agents correctly and
that code, not the AI, keeps every promise; it does not show how the live AI behaves.
"""

import json
import sys
from decimal import Decimal
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from stand_in import StandIn  # noqa: E402

from loanpilot.agent import RunLog, TemporaryError  # noqa: E402
from loanpilot.llm import LLMError  # noqa: E402
from loanpilot.service import LoanPilotService  # noqa: E402
from loanpilot.store import KnownPersonalData  # noqa: E402
from loanpilot.workflow import orchestrator as O  # noqa: E402
from loanpilot.workflow.cases import CaseError  # noqa: E402
from loanpilot.workflow.orchestrator import Event, Orchestrator, UnsupportedEvent  # noqa: E402
from loanpilot.workflow.sqlite_store import SqliteStore  # noqa: E402


@pytest.fixture(scope="module")
def svc():
    return LoanPilotService()


class Rig:
    """One database file and any number of orchestrators over it (a second one plays 'after a restart')."""

    def __init__(self, svc, tmp_path, **kw):
        self.svc, self.tmp, self.kw = svc, tmp_path, kw
        self.store = SqliteStore(tmp_path / "lp.db")
        self.log = RunLog(tmp_path / "log.jsonl", kw.get("known", KnownPersonalData()))

    def orchestrator(self, standin, **kw) -> Orchestrator:
        return Orchestrator(self.svc, self.store, lambda: standin, self.log, model="scripted", **{**self.kw, **kw})


@pytest.fixture
def rig(svc, tmp_path):
    return Rig(svc, tmp_path)


def rate_change(svc, loan="LN00005"):
    return Event("rate_change", svc.borrower_of(loan), loan, {"effective_date": "2026-12-04"})


def offer(svc, loan):
    return Event("new_offer", svc.borrower_of(loan), loan, {"offer_id": "any"})


def steps(rig, case_id):
    return [(e["step"], e["status"]) for e in rig.store.trace(case_id) if e["kind"] == "step"]


# ================================================================ 5.1 the route
def test_a_rate_change_runs_every_agent_in_order_and_stops_at_the_persons_approval(rig, svc):
    standin = StandIn(svc)
    case = rig.orchestrator(standin).submit(rate_change(svc))
    assert case.state == "waiting_for_approval" and case.proposal.numbers_verified
    assert standin.agents == ["monitor", "scenario", "planner", "explainer"]
    assert [s for s, st in steps(rig, case.case_id) if st == "done"] == ["monitor", "scenario", "planner", "explainer", "number_check"]
    assert [t.to_state for t in case.history] == ["analysing", "waiting_for_approval"] and case.decision is None  # nothing is decided without a person
    assert case.proposal.recommended in case.proposal.options and "keep the end date, raise the EMI" in case.proposal.recommended
    saved = rig.store.load_case(case.case_id)
    assert saved.proposal.explanation == case.proposal.explanation and saved.state == case.state


def test_the_proposal_carries_the_engines_figures_with_the_explanation(rig, svc):
    case = rig.orchestrator(StandIn(svc)).submit(rate_change(svc))
    extra = rig.store.extra(case.case_id)
    assert extra["route"] == ["monitor", "scenario", "planner", "explainer", "number_check", "approval"]
    assert set(extra["options"]) == set(case.proposal.options) and extra["recommended"] == case.proposal.recommended
    figures = extra["options"][case.proposal.recommended]["decisions"][0]["figures"]
    assert figures["emi"] == "38367.77" and figures["months"] == "119"  # the engine's own value for this option (DC05), as text
    assert case.proposal.explanation.rstrip().endswith("confirm it with the bank.") or "estimate" in case.proposal.explanation.lower()


def test_dc01_a_switch_that_pays_and_dc02_one_that_does_not(rig, svc):
    standin = StandIn(svc)
    one = rig.orchestrator(standin).submit(offer(svc, "LN00001"))
    two = rig.orchestrator(standin).submit(offer(svc, "LN00002"))
    assert one.proposal.recommended == "LN00001: Switch" and one.proposal.options == ("LN00001: Switch", "LN00001: Stay")
    assert two.proposal.recommended == "LN00002: Stay" and two.proposal.options == ("LN00002: Stay",)
    assert standin.agents.count("planner") == 0 and standin.agents.count("scenario") == 0  # D-048: the verdict goes straight to the Explainer


def test_dc06_the_teaser_case_is_explained_not_switched(rig, svc):
    case = rig.orchestrator(StandIn(svc)).submit(offer(svc, "LN00006"))
    assert case.proposal.recommended == "LN00006: Stay" and case.proposal.numbers_verified


def test_a_bonus_asks_for_the_expected_return_and_goes_on_when_the_person_gives_it(rig, svc):
    loan = "LN00004"
    borrower = svc.borrower_of(loan)
    svc.person_facts.pop(("investment_return", borrower), None)
    o = rig.orchestrator(StandIn(svc))
    case = o.submit(Event("bonus", borrower, loan, {"amount": "200000"}))
    assert case.state == "handed_over" and "the return you expect from investing" in case.history[-1].note
    assert case.checkpoint_id and rig.store.checkpoint(case.checkpoint_id)  # a checkpoint exists, so nothing is lost
    svc.give_investment_return(borrower, Decimal("8"), "before tax")
    try:
        case = o.resume(case.case_id)
    finally:
        svc.person_facts.pop(("investment_return", borrower), None)
    assert case.state == "waiting_for_approval" and "prepay" in case.proposal.recommended
    assert [t.to_state for t in case.history] == ["analysing", "handed_over", "analysing", "waiting_for_approval"]


def test_an_income_change_goes_scenario_planner_explainer(rig, svc):
    borrower = svc.borrower_of("LN00005")
    income = (Decimal(svc.borrower_row(borrower)["monthly_net_income_inr"]) * Decimal("0.8")).quantize(Decimal("1"))
    standin = StandIn(svc)
    case = rig.orchestrator(standin).submit(Event("income_change", borrower, None, {"new_monthly_income": str(income)}))
    assert case.state == "waiting_for_approval" and standin.agents == ["scenario", "planner", "explainer"]


def test_dc07_which_loan_first_goes_through_the_planner_alone(rig, svc):
    standin = StandIn(svc)
    case = rig.orchestrator(standin).submit(Event("borrower_question", "B0007", None, {"topic": "loan_order", "amount": "300000"}))
    assert case.state == "waiting_for_approval" and standin.agents == ["planner", "explainer"]
    assert case.proposal.recommended.startswith("put the money into LN0000")


def test_a_question_with_no_topic_asks_which_instead_of_guessing(rig, svc):
    standin = StandIn(svc)
    case = rig.orchestrator(standin).submit(Event("borrower_question", "B0007", None, {"text": "what now?"}))
    assert case.state == "handed_over" and "'refinance'" in case.history[-1].note and "'loan_order'" in case.history[-1].note
    assert standin.calls == []  # the AI was never asked
    other = rig.orchestrator(standin).submit(Event("borrower_question", "B0007", None, {"topic": "weather"}))
    assert other.state == "handed_over" and standin.calls == []


def test_missing_details_are_asked_for_never_assumed(rig, svc):
    standin = StandIn(svc)
    o = rig.orchestrator(standin)
    cases = [o.submit(Event("rate_change", svc.borrower_of("LN00005"), "LN00005", {})),
             o.submit(Event("rate_change", svc.borrower_of("LN00005"), "LN00005", {"effective_date": "not a date"})),
             o.submit(Event("bonus", svc.borrower_of("LN00004"), "LN00004", {})),
             o.submit(Event("bonus", svc.borrower_of("LN00004"), "LN00004", {"amount": "-5"})),
             o.submit(Event("income_change", "B0001", None, {})),
             o.submit(Event("new_offer", svc.borrower_of("LN00001"), None, {})),
             o.submit(Event("borrower_question", svc.borrower_of("LN00001"), None, {"topic": "refinance"}))]
    assert all(c.state == "handed_over" and c.history[-1].note.startswith("I need from you") for c in cases)
    assert standin.calls == []


def test_a_letter_is_not_the_orchestrators_job_and_bad_events_open_no_case(rig, svc):
    o = rig.orchestrator(StandIn(svc))
    with pytest.raises(UnsupportedEvent):
        o.create(Event("letter_uploaded", "B0001"))
    with pytest.raises(CaseError):
        o.create(Event("earthquake", "B0001"))
    with pytest.raises(CaseError):
        o.create(Event("rate_change", "B0001", "LN00005", {}))  # LN00005 is not B0001's loan
    with pytest.raises(Exception):
        o.create(Event("rate_change", "B9999", None, {}))
    assert rig.store.case_ids() == []


# ================================================================ 5.2 the approval flow
def test_approving_records_the_decision_and_saves_the_plan_as_the_baseline(rig, svc):
    o = rig.orchestrator(StandIn(svc))
    case = o.submit(rate_change(svc))
    done = o.decide(case.case_id, "approve")
    assert done.state == "approved" and done.decision["chosen"] == case.proposal.recommended
    record = rig.store.decision(done.decision["decision_id"])
    assert record["chosen"] == case.proposal.recommended and record["loan_id"] == "LN00005" and tuple(record["options_shown"]) == case.proposal.options
    baseline = rig.store.current_baseline("LN00005")
    assert baseline["baseline_id"] == done.decision["baselines"][0] and baseline["decision_id"] == record["decision_id"]
    assert baseline["plan"]["decisions"][0]["figures"]["emi"] == "38367.77"
    assert rig.store.load_case(case.case_id).state == "approved"  # saved


def test_a_decision_is_final_and_cannot_be_made_twice(rig, svc):
    o = rig.orchestrator(StandIn(svc))
    case = o.submit(rate_change(svc))
    o.decide(case.case_id, "approve")
    for again in ("approve", "reject"):
        with pytest.raises(CaseError):
            o.decide(case.case_id, again, reason="changed my mind")
    assert len(rig.store.baselines_of("LN00005")) == 1 and rig.store._db.execute("SELECT COUNT(*) FROM decisions").fetchone()[0] == 1


def test_changing_to_another_shown_option_records_it_and_saves_that_plan(rig, svc):
    o = rig.orchestrator(StandIn(svc))
    case = o.submit(rate_change(svc))
    other = next(x for x in case.proposal.options if x != case.proposal.recommended)
    done = o.decide(case.case_id, "change", chosen=other, reason="I want the lowest EMI")
    assert done.state == "changed" and done.decision["chosen"] == other
    assert rig.store.current_baseline("LN00005")["plan"]["chosen"] == other
    assert rig.store.decision(done.decision["decision_id"])["reason"] == "I want the lowest EMI"


def test_rejecting_needs_a_reason_records_it_and_saves_no_baseline(rig, svc):
    o = rig.orchestrator(StandIn(svc))
    case = o.submit(rate_change(svc))
    with pytest.raises(CaseError):
        o.decide(case.case_id, "reject")
    assert rig.store.load_case(case.case_id).state == "waiting_for_approval"
    done = o.decide(case.case_id, "reject", reason="not now")
    assert done.state == "rejected" and done.decision["baselines"] == [] and rig.store.current_baseline("LN00005") is None
    assert rig.store.decision(done.decision["decision_id"])["chosen"] == "rejected"


def test_a_change_must_name_a_shown_option_or_give_a_reason(rig, svc):
    o = rig.orchestrator(StandIn(svc))
    case = o.submit(rate_change(svc))
    with pytest.raises(CaseError):
        o.decide(case.case_id, "change", chosen="something never shown")
    done = o.decide(case.case_id, "change", chosen="my own plan", reason="my bank offered me something else")
    assert done.state == "changed" and done.decision["baselines"] == []  # nothing the engine priced, so no baseline


def test_a_case_that_is_not_waiting_cannot_be_decided(rig, svc):
    o = rig.orchestrator(StandIn(svc))
    asked = o.submit(Event("borrower_question", "B0007", None, {}))
    with pytest.raises(CaseError):
        o.decide(asked.case_id, "approve")
    fresh = o.create(rate_change(svc))
    with pytest.raises(CaseError):
        o.decide(fresh.case_id, "approve")


def test_personal_data_in_the_persons_reason_is_refused_and_the_case_stays_waiting(svc, tmp_path):
    rig = Rig(svc, tmp_path, known=KnownPersonalData(names=("Ananya Rao",)))
    o = rig.orchestrator(StandIn(svc))
    case = o.submit(rate_change(svc))
    with pytest.raises(Exception):
        o.decide(case.case_id, "reject", reason="Ananya Rao does not agree")
    assert rig.store.load_case(case.case_id).state == "waiting_for_approval"
    assert o.decide(case.case_id, "reject", reason="not now").state == "rejected"


def test_a_plan_with_several_decisions_is_one_combined_plan(rig, svc):
    case = rig.orchestrator(StandIn(svc)).submit(rate_change(svc))
    assert len(case.proposal.options) >= 2  # a rate change has several options, and one decision
    # build a two-decision proposal straight from the Planner's two decisions on one loan (rate change and a prepayment)
    from loanpilot.agents.explainer import explainer_eval as E
    run = O._Run(case, "r", None, None, None, None, None)
    run.planner, run.monitor = E.loan_planner_outcome(svc, "LN00005"), None
    options, recommended, figures = rig.orchestrator(StandIn(svc))._options(run)
    assert len(run.planner.recommendations) == 2 and recommended in options and len(set(options)) == len(options)
    assert recommended.count(";") == 1 and recommended.startswith("Options after the rate change on LN00005: ")
    assert all(len(figures[o]["decisions"]) == 2 for o in options)
    assert len(options) >= 3  # the recommended plan, and each decision's alternatives swapped in one at a time


# ================================================================ 5.3 checkpoint and resume: kill, restart, resume
def test_killing_the_process_mid_run_then_resuming_gives_the_same_result(svc, tmp_path):
    whole = Rig(svc, tmp_path / "whole").orchestrator(StandIn(svc)).submit(rate_change(svc))  # the uninterrupted run, for comparison

    rig = Rig(svc, tmp_path / "killed")
    with pytest.raises(KeyboardInterrupt):  # the process is killed while the Planner is working
        rig.orchestrator(StandIn(svc, fail={"planner": KeyboardInterrupt()})).submit(rate_change(svc))
    assert rig.store.load_case("CASE-0001").state == "analysing"  # cut off in the middle, nothing decided, nothing lost

    after_restart = rig.orchestrator(StandIn(svc))  # a new process: a new orchestrator over the same file
    assert after_restart.recover() == ["CASE-0001"]
    cut = rig.store.load_case("CASE-0001")
    assert cut.state == "handed_over" and "the process stopped" in cut.history[-1].note and rig.store.checkpoint(cut.checkpoint_id)
    assert after_restart.recover() == []  # nothing left to recover

    resumed = after_restart.resume("CASE-0001")
    assert resumed.state == "waiting_for_approval"
    assert (resumed.proposal.recommended, resumed.proposal.options, resumed.proposal.explanation) == (whole.proposal.recommended, whole.proposal.options, whole.proposal.explanation)
    assert [t.to_state for t in resumed.history] == ["analysing", "handed_over", "analysing", "waiting_for_approval"]


def test_a_case_still_running_in_this_process_is_not_taken_over(rig, svc):
    o = rig.orchestrator(StandIn(svc))
    case = o.create(rate_change(svc))
    case.start("system")
    rig.store.save_case(case)
    o._running.add(case.case_id)
    assert o.recover() == []
    o._running.clear()
    assert o.recover() == [case.case_id]


def test_a_case_cut_off_before_its_analysis_began_is_not_left_waiting_forever(svc, tmp_path):
    """Killed between opening a case and running it: the case is still 'new' and nothing would ever run it. Recovery hands it over; resume runs it."""
    rig = Rig(svc, tmp_path)
    case = rig.orchestrator(StandIn(svc)).create(rate_change(svc))  # opened, never run: the process died here
    assert rig.store.load_case(case.case_id).state == "new"
    restarted = rig.orchestrator(StandIn(svc))
    assert restarted.recover() == [case.case_id] and restarted.recover() == []
    cut = rig.store.load_case(case.case_id)
    assert cut.state == "handed_over" and "before this case was analysed" in cut.history[-1].note and rig.store.checkpoint(cut.checkpoint_id)
    done = restarted.resume(case.case_id)
    assert done.state == "waiting_for_approval" and [t.to_state for t in done.history] == ["handed_over", "analysing", "waiting_for_approval"]


def test_recovery_takes_both_kinds_of_cut_off_case_and_leaves_finished_ones_alone(svc, tmp_path):
    rig = Rig(svc, tmp_path)
    o = rig.orchestrator(StandIn(svc))
    finished = o.submit(rate_change(svc))
    never_run = o.create(offer(svc, "LN00001"))
    mid_run = o.create(offer(svc, "LN00002"))
    cut = rig.store.load_case(mid_run.case_id)
    cut.start("system")
    rig.store.save_case(cut)
    assert sorted(rig.orchestrator(StandIn(svc)).recover()) == sorted([never_run.case_id, mid_run.case_id])
    assert rig.store.load_case(finished.case_id).state == "waiting_for_approval"  # a finished case is never touched


def test_only_a_handed_over_case_can_be_resumed_and_only_a_new_one_run(rig, svc):
    o = rig.orchestrator(StandIn(svc))
    waiting = o.submit(rate_change(svc))
    with pytest.raises(CaseError):
        o.resume(waiting.case_id)
    with pytest.raises(CaseError):
        o.run(waiting.case_id)
    o._running.add(waiting.case_id)
    with pytest.raises(CaseError):
        o.run(waiting.case_id)


# ================================================================ 5.4 and 5.5 every failure ends in a hand-over with a checkpoint
AGENT_FOR_EVENT = [("monitor", lambda svc: rate_change(svc)), ("scenario", lambda svc: rate_change(svc)), ("planner", lambda svc: rate_change(svc)),
                   ("explainer", lambda svc: rate_change(svc)), ("monitor", lambda svc: offer(svc, "LN00001"))]


@pytest.mark.parametrize("agent,make", AGENT_FOR_EVENT)
@pytest.mark.parametrize("failure", [LLMError("the key was refused"), RuntimeError("something broke inside")], ids=["model unusable", "unexpected error"])
def test_a_failure_at_any_step_ends_in_a_visible_hand_over_with_a_checkpoint(rig, svc, agent, make, failure):
    case = rig.orchestrator(StandIn(svc, fail={agent: failure})).submit(make(svc))
    assert case.state == "handed_over" and case.proposal is None and case.decision is None
    assert case.history[-1].note and case.checkpoint_id and rig.store.checkpoint(case.checkpoint_id)
    assert rig.store.load_case(case.case_id).state == "handed_over"  # saved, visible
    with pytest.raises(CaseError):
        rig.orchestrator(StandIn(svc)).decide(case.case_id, "approve")  # the default is to do nothing


def test_a_temporary_failure_is_retried_and_the_case_goes_through(rig, svc):
    case = rig.orchestrator(StandIn(svc, fail={"planner": TemporaryError("busy")})).submit(rate_change(svc))
    assert case.state == "waiting_for_approval"


def test_a_handed_over_case_can_be_resumed_after_the_cause_is_fixed(rig, svc):
    case = rig.orchestrator(StandIn(svc, fail={"explainer": LLMError("down")})).submit(rate_change(svc))
    assert case.state == "handed_over"
    healthy = rig.orchestrator(StandIn(svc))
    assert healthy.resume(case.case_id).state == "waiting_for_approval"


def test_an_explanation_with_a_figure_of_its_own_is_refused_three_times_then_handed_over_with_the_engines_figures(rig, svc):
    standin = StandIn(svc, bad_text=True)
    case = rig.orchestrator(standin).submit(rate_change(svc))
    assert case.state == "handed_over" and case.proposal is None
    assert standin.agents.count("explainer") == 1 and sum(1 for c in standin.calls if c["system"].startswith("You are the Explainer")) == 3
    table = rig.store.extra(case.case_id)["engine_figures"]
    assert table and table[0]["rows"]  # the person gets the engine's own figures instead of an explanation
    assert "5 rupees" not in json.dumps(table)


def test_the_number_check_cannot_be_skipped_a_failed_check_never_reaches_approval(rig, svc, monkeypatch):
    monkeypatch.setattr(O, "number_check", lambda *a, **k: ["a figure does not match the engine"])
    case = rig.orchestrator(StandIn(svc)).submit(rate_change(svc))
    assert case.state == "handed_over" and case.proposal is None and "did not pass the number check" in case.history[-1].note
    assert ("number_check", "done") not in steps(rig, case.case_id)
    check = [e for e in rig.store.trace(case.case_id) if e["kind"] == "number_check"]
    assert check and check[0]["passed"] is False


def test_a_verdict_the_engine_would_not_give_is_never_recorded(rig, svc):
    case = rig.orchestrator(StandIn(svc, wrong_verdict="Switch")).submit(offer(svc, "LN00002"))  # DC02: the engine says Stay
    assert case.state == "handed_over" and case.proposal is None


def test_the_planner_choosing_hand_over_or_more_options_stops_the_case(rig, svc):
    for choice in ("handover", "scenario"):
        case = rig.orchestrator(StandIn(svc, planner_next=choice)).submit(rate_change(svc))
        assert case.state == "handed_over" and case.proposal is None


def test_the_cost_cap_stops_a_run_and_hands_over(rig, svc):
    case = rig.orchestrator(StandIn(svc), cap_per_run=Decimal("0.00003")).submit(rate_change(svc))  # each scripted call costs 0.000018
    assert case.state == "handed_over" and "cost cap" in case.history[-1].note


def test_the_days_cost_is_kept_across_cases_and_restarts(svc, tmp_path):
    rig = Rig(svc, tmp_path)
    rig.orchestrator(StandIn(svc)).submit(rate_change(svc))
    spent = rig.store.spent_today()
    assert spent > 0
    capped = rig.orchestrator(StandIn(svc), cap_per_day=spent + Decimal("0.00001")).submit(rate_change(svc))
    assert capped.state == "handed_over" and "cost cap" in capped.history[-1].note


# ================================================================ the live trace and privacy
def test_the_trace_shows_every_agent_every_tool_and_every_state_change(rig, svc):
    case = rig.orchestrator(StandIn(svc)).submit(rate_change(svc))
    trace = rig.store.trace(case.case_id)
    assert [e["seq"] for e in trace] == list(range(1, len(trace) + 1))
    assert {e["agent"] for e in trace if "agent" in e} == {"monitor", "scenario", "planner", "explainer"}
    assert {"detect_benchmark_changes", "replan_rate_change", "run_standard_scenarios", "record_recommendation", "choose_next_step"} <= {e["tool"] for e in trace if e["kind"] == "tool_call"}
    states = [(e["from"], e["to"]) for e in trace if e["kind"] == "case_state"]
    assert states == [(None, "new"), ("new", "analysing"), ("analysing", "waiting_for_approval")]
    assert all(e["case_id"] == case.case_id for e in trace)


def test_the_observer_hears_the_same_events_as_they_happen(svc, tmp_path):
    heard = []
    rig = Rig(svc, tmp_path)
    case = rig.orchestrator(StandIn(svc), observer=heard.append).submit(rate_change(svc))
    assert [e["kind"] for e in heard][0] == "case_state" and len(heard) == len(rig.store.trace(case.case_id))


def test_a_name_in_the_persons_question_reaches_neither_the_model_the_log_the_trace_nor_the_database(svc, tmp_path):
    known = KnownPersonalData(names=("Ananya Rao",), addresses=("12 Lake Road",))
    rig = Rig(svc, tmp_path, known=known)
    standin = StandIn(svc)
    case = rig.orchestrator(standin).submit(Event("new_offer", svc.borrower_of("LN00001"), "LN00001", {"text": "I am Ananya Rao of 12 Lake Road, should I switch?"}))
    assert case.state == "waiting_for_approval"
    everything = standin.everything_sent + (tmp_path / "log.jsonl").read_text() + json.dumps(rig.store.trace(case.case_id))
    everything += "".join(str(row[0]) for table in ("cases", "case_extras", "trace", "checkpoints", "decisions") for row in rig.store._db.execute(f"SELECT * FROM {table}").fetchall())
    assert "Ananya" not in everything and "Lake Road" not in everything


def test_two_cases_for_one_borrower_are_kept_apart(rig, svc):
    o = rig.orchestrator(StandIn(svc))
    a, b = o.submit(rate_change(svc)), o.submit(offer(svc, "LN00005"))
    assert a.case_id != b.case_id and rig.store.case_ids(borrower_id=a.borrower_id) == [a.case_id, b.case_id]
    o.decide(a.case_id, "approve")
    assert rig.store.load_case(b.case_id).state == "waiting_for_approval"  # deciding one does not touch the other


def test_nothing_in_the_orchestrator_can_move_money_or_switch_a_loan():
    source = Path(O.__file__).read_text(encoding="utf-8").lower()
    for word in ("transfer_funds", "send_payment", "sign_loan", "apply_for", "disburse"):
        assert word not in source


# ================================================================ what screens 4 to 8 read (all of it saved with the case, the engine's own figures)
def test_a_rate_change_case_saves_what_the_scenario_planner_and_explanation_pages_show(rig, svc):
    case = rig.orchestrator(StandIn(svc)).submit(rate_change(svc))
    x = rig.store.extra(case.case_id)
    assert x["currency"] == "rupees"
    sc = x["scenarios"]  # screen 5: what the Scenario agent priced, every figure the engine's
    assert sc["options"] and {"name", "emi", "months", "end_date", "total_interest", "extra_cost", "affordability", "change_from_base", "source"} <= set(sc["options"][0])
    assert any(o["source"] == "run_standard_scenarios" and o["change_from_base"] for o in sc["options"]) and sc["assumptions"]
    base = next(o for o in sc["options"] if o["name"] == "keep the EMI, change the tenure")
    assert (base["emi"], base["months"]) == ("31361.24", "171")  # DC05: 171 months, not 162
    pl = x["planner"]  # screens 7 and 8: the goal, the recommendation, why, what would change it
    assert pl["goal"] == "lowest total cost" and pl["items"][0]["recommended"] == "keep the end date, raise the EMI" and pl["items"][0]["reasons"]
    assert x["monitor"]["what_changed"] and x["monitor"]["verdicts"] == []  # a rate change has no switch-or-stay verdict
    assert x["tries"] == 1 and x["route"][-2:] == ["number_check", "approval"]


def test_every_figure_in_the_saved_explanation_text_is_one_the_engine_gave(rig, svc):
    x = rig.store.extra(rig.orchestrator(StandIn(svc)).submit(rate_change(svc)).case_id)
    figures = {f["n"]: f for f in x["figures"]}
    parts = [part for paragraph in x["paragraph_parts"] for part in paragraph["parts"]]
    kinds = {kind for kind, _ in parts}
    assert kinds <= {"text", "term", "figure"} and "text" in kinds
    shown = [value for kind, value in parts if kind == "figure"]
    assert all(n in figures for n in shown)  # no figure in the text without an engine figure behind it
    for paragraph in x["paragraph_parts"]:  # the readable text is the parts joined, with the engine's figure in place of each slot
        joined = "".join(value if kind in ("text", "term") else figures[value]["display"] for kind, value in paragraph["parts"])
        assert joined in x["paragraphs"]
    assert all(f["display"] and f["source"] for f in figures.values())


def test_a_switch_or_stay_case_saves_the_engines_evidence_for_the_refinance_page(rig, svc):
    one = rig.store.extra(rig.orchestrator(StandIn(svc)).submit(offer(svc, "LN00001")).case_id)
    v = one["monitor"]["verdicts"][0]
    assert v["verdict"] == "Switch" and v["best_offer"]["is_teaser"] and v["best_offer"]["offer_id"] == "OF0211"
    assert v["best_offer"]["cost"]["processing_fee"] == "15000.00" and v["best_offer"]["break_even"]["switching_cost"] == "49700.00"  # the engine's own total, not a sum made by the page
    assert v["best_offer"]["break_even"]["break_even_month"] == 15 and v["best_offer"]["margin"]["passed"] and v["teaser_note"] and v["estimate"]
    assert one["scenarios"] is None and one["planner"] is None  # no scenarios were priced and no plan was made
    two = rig.store.extra(rig.orchestrator(StandIn(svc)).submit(offer(svc, "LN00002")).case_id)
    assert two["monitor"]["verdicts"][0]["verdict"] == "Stay" and two["monitor"]["verdicts"][0]["best_offer"] is None


def test_every_step_reports_what_the_run_has_cost_so_far_in_rupees_against_the_caps(rig, svc):
    case = rig.orchestrator(StandIn(svc), cap_per_run=Decimal("2"), cap_per_day=Decimal("20")).submit(rate_change(svc))
    costs = [e for e in rig.store.trace(case.case_id) if e["kind"] == "cost"]
    assert len(costs) == 5  # one after each of the five steps
    totals = [Decimal(c["run_total"]) for c in costs]
    assert totals == sorted(totals) and totals[0] > 0 and totals[-1] < Decimal("2")  # only ever grows, and stays under the cap
    assert all(c["currency"] == "rupees" and c["cap_per_run"] == "2" and c["cap_per_day"] == "20" and Decimal(c["day_total"]) >= Decimal(c["run_total"]) for c in costs)


def test_a_case_that_needs_a_value_only_the_person_can_give_says_exactly_which(rig, svc):
    borrower = svc.borrower_of("LN00004")
    svc.person_facts.pop(("investment_return", borrower), None)
    o = rig.orchestrator(StandIn(svc))
    bonus = o.submit(Event("bonus", borrower, "LN00004", {"amount": "200000"}))
    x = rig.store.extra(bonus.case_id)
    assert x["needs"][0]["kind"] == "investment_return" and bonus.state == "handed_over" and x["handover"]["checkpoint_id"] == bonus.checkpoint_id
    mclr = next(l for l, r in svc.loans.items() if r["benchmark_type"] == "mclr" and Decimal(r["outstanding_principal_inr"]) > 0)
    fee = o.submit(offer(svc, mclr))
    assert rig.store.extra(fee.case_id)["needs"][0]["kind"] == "conversion_fee"
    assert rig.store.extra(o.submit(Event("borrower_question", "B0007", None, {})).case_id)["needs"][0]["kind"] == "event_detail"
    down = rig.orchestrator(StandIn(svc, fail={"planner": LLMError("down")})).submit(rate_change(svc))
    y = rig.store.extra(down.case_id)
    assert "needs" not in y and y["handover"]["reason"] and "monitor" in y["handover"]["steps_done"]  # a failure is not something the person can fix by typing


def test_resuming_replaces_the_old_hand_over_data_with_the_new_result(rig, svc):
    borrower = svc.borrower_of("LN00004")
    svc.person_facts.pop(("investment_return", borrower), None)
    o = rig.orchestrator(StandIn(svc))
    case = o.submit(Event("bonus", borrower, "LN00004", {"amount": "200000"}))
    assert "needs" in rig.store.extra(case.case_id)
    svc.give_investment_return(borrower, Decimal("8"), "before tax")
    try:
        done = o.resume(case.case_id)
    finally:
        svc.person_facts.pop(("investment_return", borrower), None)
    x = rig.store.extra(case.case_id)
    assert done.state == "waiting_for_approval" and "needs" not in x and "handover" not in x and x["scenarios"]["options"]


def test_the_biggest_loans_in_the_data_save_cleanly_so_a_large_figure_is_never_mistaken_for_personal_data(rig, svc):
    biggest = max(svc.loans, key=lambda l: Decimal(svc.loans[l]["outstanding_principal_inr"]))
    case = rig.orchestrator(StandIn(svc)).submit(Event("rate_change", svc.borrower_of(biggest), biggest, {"effective_date": "2026-12-04"}))
    assert case.state in ("waiting_for_approval", "handed_over")
    if case.state == "waiting_for_approval":
        assert rig.store.extra(case.case_id)["scenarios"]["options"]  # the figures were saved in full
    approved = rig.orchestrator(StandIn(svc)).decide(case.case_id, "approve") if case.state == "waiting_for_approval" else None
    assert approved is None or approved.state == "approved"  # and the decision with those figures was recorded


def test_which_loan_first_without_an_amount_asks_for_it_and_never_picks_one(rig, svc):
    standin = StandIn(svc)
    for detail in ({"topic": "loan_order"}, {"topic": "loan_order", "amount": "0"}, {"topic": "loan_order", "amount": "abc"}):
        case = rig.orchestrator(standin).submit(Event("borrower_question", "B0007", None, detail))
        x = rig.store.extra(case.case_id)
        assert case.state == "handed_over" and "the amount you could put towards your loans" in case.history[-1].note and "unexpected" not in case.history[-1].note
        assert x["needs"][0]["kind"] == "event_detail" and standin.calls == []  # the AI was never asked


def test_a_bonus_case_saves_the_prepay_or_invest_comparison_exactly_as_the_engine_gave_it(rig, svc):
    borrower = "B0004"
    svc.give_investment_return(borrower, Decimal("7"), "after tax")
    try:
        case = rig.orchestrator(StandIn(svc)).submit(Event("bonus", borrower, "LN00004", {"amount": "300000"}))
    finally:
        svc.person_facts.pop(("investment_return", borrower), None)
    assert case.state == "waiting_for_approval"
    saved = rig.store.extra(case.case_id)["scenarios"]["comparisons"]
    assert len(saved) == 1 and saved[0]["assumed_return_pct"] == "7" and saved[0]["return_basis"] == "after tax"  # the person's own figure, shown beside the result
    svc.give_investment_return(borrower, Decimal("7"), "after tax")
    try:
        engine = svc.prepay_or_invest("LN00004", Decimal("300000"))["comparison"]
    finally:
        svc.person_facts.pop(("investment_return", borrower), None)
    c = saved[0]["comparison"]
    assert (c["prepay_value"], c["invest_value"], c["interest_saved"]) == (str(engine.prepay_value), str(engine.invest_value), str(engine.interest_saved))


def test_which_loan_first_saves_the_engines_own_ranking_with_its_figures(rig, svc):
    case = rig.orchestrator(StandIn(svc)).submit(Event("borrower_question", "B0007", None, {"topic": "loan_order", "amount": "100000"}))
    item = rig.store.extra(case.case_id)["planner"]["items"][0]
    engine = svc.prepayment_priority("B0007", Decimal("100000"))
    ranked = engine["ranked"]
    assert [r["loan_id"] for r in item["ranking"]] == [r.loan_id for r in ranked] and item["ranking"][0]["loan_id"] == "LN00009"
    assert [r["figures"]["return_pct"] for r in item["ranking"]] == [str(r.return_pct) for r in ranked]
