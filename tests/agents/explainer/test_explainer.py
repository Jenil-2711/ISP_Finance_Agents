"""The Explainer (plan item 4.5), tested on the fake client: no internet, no real AI.

Outside behaviour: given these scripted replies, this explanation (with the engine's figures filled in by code), this refusal, or this
hand-over comes out. The expected figures come from the engine's own results, formatted separately in the tests."""

from decimal import Decimal

import pytest

from loanpilot.agent import Budget, RunLog
from loanpilot.agents.explainer import build_catalog, inr, start_explainer
from loanpilot.agents.explainer.explainer import CLOSE_NOTE, ESTIMATE_NOTE, FORBIDDEN, MAX_TRIES, DECIDE_NOTE, number_check, parse
from loanpilot.agents.planner import PlannerRequest, start_planner
from loanpilot.agents.refinance_monitor import MonitorRequest, start_monitor
from loanpilot.agents.scenario import ScenarioRequest, run_scenario_agent, scenario_runtime
from loanpilot.llm import FakeClient, LLMError, LLMResponse, ToolCall, Usage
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


def say(text="done"):
    return LLMResponse(text=text, usage=Usage(10, 5))


def make_log(tmp_path, known=KnownPersonalData()):
    return RunLog(tmp_path / "log.jsonl", known)


# ---------------------------------------------------------------- the inputs: real outcomes from the real agents, scripted
def scenario(svc, tmp_path, request, script):
    rt = scenario_runtime(FakeClient(script), svc, request, make_log(tmp_path), Budget(D(100), D(100)), model="m")
    return run_scenario_agent(request, svc, rt, "scen")


def planner(svc, tmp_path, event, request, sc, recs, steps=(MONITOR, SCENARIO)):
    route = Route(event)
    for s in steps:
        route.choose(s)
    route.choose(PLANNER)
    script = [*[call("record_recommendation", decision_id=d, option_id=o, reasons=["It is the engine's first choice."]) for d, o in recs], call("choose_next_step", next_step=EXPLAINER, reason="ok"), say()]
    return start_planner(FakeClient(script), svc, request, route, make_log(tmp_path), Budget(D(100), D(100)), model="m").run("plan")


def dc05(svc, tmp_path):
    sc = scenario(svc, tmp_path, ScenarioRequest("rate_change", "B0005", "LN00005"), [call("replan_rate_change", loan_id="LN00005"), say()])
    return planner(svc, tmp_path, "rate_change", PlannerRequest("rate_change", "B0005", "LN00005", scenario=sc), sc, [("d1", "d1.2")])


def monitor(svc, tmp_path, borrower, loan, extra=(), verdict_="Switch"):
    ev = [call("scan_better_offers", loan_id=loan), call("check_rules", loan_id=loan), *extra, call("record_verdict", loan_id=loan, verdict=verdict_), say()]
    req = MonitorRequest("borrower_question", borrower, loan, question="should I switch?")
    return start_monitor(FakeClient(ev), svc, req, make_log(tmp_path), Budget(D(100), D(100)), model="m").run("mon")


def teaser_args(svc, loan):
    pos = svc.position(loan)
    return dict(amount=float(pos.balance), months=pos.original_tenure_months - pos.emis_paid, loan_type=pos.loan_type, credit_score=int(svc.borrower_row(svc.borrower_of(loan))["credit_score"]), balance_transfer=True)


GOOD_DC05 = ("[d1] My proposal is to {d1.rec.label}. Your EMI would go up from {d1.base.emi} to {d1.rec.emi}, and your loan would still end on {d1.rec.end_date}, "
             "{d1.rec.months} from now. You would pay {d1.rec.total_interest} in interest, against {d1.base.total_interest} if you change nothing. The cost is a bigger payment every month, so check that you can carry it.")


def explain(tmp_path, planner_=None, monitor_=None, script=None, cap=D(100), known=KnownPersonalData()):
    client = FakeClient(script if script is not None else [say(GOOD_DC05)])
    log = make_log(tmp_path, known)
    return start_explainer(client, planner_, monitor_, log, Budget(cap, cap), known, model="m"), client, log


def error_free(session, run_id="e"):
    return session.run(run_id)


# ---------------------------------------------------------------- no tools
def test_the_explainer_has_no_tools_and_the_model_is_offered_none(tmp_path, svc):
    session, client, _ = explain(tmp_path, dc05(svc, tmp_path))
    session.run("e")
    assert allowed_tools("explainer") == () and session.runtime.registry.names() == [] and client.calls[0]["tools"] == []


# ---------------------------------------------------------------- DC05: the happy path
def test_the_figures_in_the_explanation_are_the_engines_exact_values_filled_in_by_code(tmp_path, svc):
    session, client, _ = explain(tmp_path, dc05(svc, tmp_path))
    out = session.run("e")
    opts = svc.rate_change_options("LN00005")["options"]
    keep, raise_ = opts[0], opts[1]
    assert out.status == "ready" and out.tries == 1 and out.number_check_passed
    text = out.text()
    for want in (inr(raise_.emi), inr(keep.emi), "5 November 2036", f"{raise_.months} months", inr(raise_.total_interest), inr(keep.total_interest)):
        assert want in text
    assert "₹38,367.77" in text and "₹31,361.24" in text and "5 November 2036" in text  # what the person reads
    assert [f.display for f in out.figures][:2] == ["₹31,361.24", "₹38,367.77"]  # numbered in order of appearance
    assert all(f.source == "the Planner's decision on LN00005" for f in out.figures)
    assert "keep the end date, raise the EMI" in text  # an option's name is the engine's own text


def test_the_ai_saw_the_values_but_wrote_only_slots(tmp_path, svc):
    session, client, _ = explain(tmp_path, dc05(svc, tmp_path))
    session.run("e")
    prompt = client.calls[0]["messages"][0]["content"]
    assert "{d1.rec.emi} = ₹38,367.77" in prompt and "{d1.base.total_interest} = ₹23,20,968.92" in prompt and "The answer slot is {d1.rec.label}" in prompt
    assert "It is the engine's first choice." in prompt  # the Planner's reasons are context


def test_the_fixed_sentences_are_added_by_code_not_the_ai(tmp_path, svc):
    session, *_ = explain(tmp_path, dc05(svc, tmp_path))
    out = session.run("e")
    assert out.estimate == ESTIMATE_NOTE + " " + DECIDE_NOTE and "confirm with your bank" in out.estimate.lower() and "advice" not in out.estimate.lower()
    assert "You did not tell me a goal, so I used the lowest total cost." in out.notes
    assert any("Benchmarks stay at today's value" in a for a in out.assumptions)  # the Scenario agent's assumption travels on
    assert "Estimate" not in GOOD_DC05 and "assum" not in GOOD_DC05.lower()  # the AI did not write them


# ---------------------------------------------------------------- the retry loop
def test_a_refused_text_is_written_again_with_the_reasons_and_the_second_try_passes(tmp_path, svc):
    session, client, _ = explain(tmp_path, dc05(svc, tmp_path), script=[say(GOOD_DC05.replace("{d1.rec.emi}", "₹38,367")), say(GOOD_DC05)])
    out = session.run("e")
    assert out.status == "ready" and out.tries == 2
    retry = client.calls[1]["messages"][0]["content"]
    assert "Your last attempt was refused" in retry and "written by you" in retry


def test_three_refused_tries_hand_over_with_the_engines_figures_as_a_plain_table(tmp_path, svc):
    session, client, log = explain(tmp_path, dc05(svc, tmp_path), script=[say("[d1] I would pay 5000 less.")] * 3)
    out = session.run_or_hand_over("e", Store(tmp_path / "store"), log)
    assert out.status == "handed_over" and out.tries == MAX_TRIES == 3 and len(client.calls) == 3
    assert f"did not pass the check {MAX_TRIES} times" in out.handover.reason and out.handover.checkpoint_id and out.paragraphs == ()
    (table,) = out.fallback
    assert table["source"] == "the Planner" and [r["option"] for r in table["rows"] if r["recommended"]] == ["keep the end date, raise the EMI"]
    assert any(r["emi"] == "38367.77" and r["total_interest"] == "1542494.89" for r in table["rows"])  # the engine's own strings
    assert out.notes and out.assumptions  # the fixed sentences are still shown


def test_the_ai_being_unreachable_or_the_cost_cap_hands_over_with_the_table(tmp_path, svc):
    session, _, log = explain(tmp_path, dc05(svc, tmp_path), script=[LLMError("bad key")])
    out = session.run_or_hand_over("e1", Store(tmp_path / "s1"), log)
    assert out.status == "handed_over" and "AI model could not be used" in out.handover.reason and out.fallback
    session2, _, log2 = explain(tmp_path, dc05(svc, tmp_path), cap=D("0.00001"))
    out2 = session2.run_or_hand_over("e2", Store(tmp_path / "s2"), log2)
    assert out2.status == "handed_over" and "cost cap" in out2.handover.reason and out2.fallback


# ---------------------------------------------------------------- what the AI may not write
def refused_with(tmp_path, svc, text, needle):
    po = dc05(svc, tmp_path)
    cat = build_catalog(po)
    paras, problems = parse(text, cat)
    assert problems and any(needle in p for p in problems), problems
    return problems


BYPASSES = [  # every way found against the Planner's old check, plus the plain digit
    "It saves twenty thousand.", "It saves about forty thousand in interest.", "Saves a million rupees.", "Saves ₹½ lakh.", "It ends 5k sooner.", "costs 1e5 less",
    "It is 10 times cheaper", "cuts interest by half", "You would save ₹99,999 a year.", "The EMI is ₹38,367 over 119 months.", "Interest is 100% lower.",
    "It is nine months shorter.", "it saves one lakh", "twice as fast", "It ends 7\u200b7 months sooner.", "saves ⅓ of it", "It saves १२ thousand", "about 4 months",
]


@pytest.mark.parametrize("sentence", BYPASSES)
def test_no_number_in_any_form_gets_past_the_check(tmp_path, svc, sentence):
    refused_with(tmp_path, svc, f"[d1] My proposal is to {{d1.rec.label}}. {sentence}", "written by you")


@pytest.mark.parametrize("sentence", ["This is guaranteed.", "You must act now.", "You should take it.", "It is risk-free.", "You are sure to save.", "It is definitely better.",
                                      "I promise this works.", "Certainly the best.", "I advise you to switch.", "You cannot lose."])
def test_the_forbidden_phrases_are_refused(tmp_path, svc, sentence):
    refused_with(tmp_path, svc, f"[d1] My proposal is to {{d1.rec.label}}. {sentence}", "words that are not allowed")


@pytest.mark.parametrize("text, needle", [
    ("My proposal is to {d1.rec.label}.", "start each paragraph"),
    ("Hello.\n[d1] My proposal is to {d1.rec.label}.", "text before the first tag"),
    ("[d1] My proposal is to {d1.rec.label}.\n[d1] Again {d1.rec.label}.", "appears twice"),
    ("[d1] My proposal is to {d1.rec.label}.\n[d2] Another.", "is not a paragraph of this case"),
    ("[d1] Your EMI is {d1.rec.emi}.", "must state the answer with {d1.rec.label}"),
    ("[d1] My proposal is {d1.rec.label} and {d1.rec.nonsense}.", "is not a slot"),
    ("[d1] My proposal is {d1.rec.label} and {v1.verdict}.", "is not a slot"),
    ("[d1] My proposal is {d1.rec.label} and {d1.rec.emi", "stray brace"),
    ("[d1] My proposal is <b>{d1.rec.label}</b>.", "markup"),
    ("[d1] My proposal is **{d1.rec.label}**.", "markup"),
    ("[d1] My proposal is {d1.rec.label}. " + "word " * 400, "longer than"),
    ("[d1]   ", "is empty"),
])
def test_each_kind_of_bad_text_is_refused_with_the_reason(tmp_path, svc, text, needle):
    refused_with(tmp_path, svc, text, needle)


def test_a_figure_of_an_alternative_must_come_with_that_options_name(tmp_path, svc):
    cat = build_catalog(dc05(svc, tmp_path))
    assert any(n.startswith("d1.alt1.") for n in cat.slots) and cat.slots["d1.alt1.emi"].requires == "d1.alt1.label" and cat.slots["d1.base.emi"].requires == ""
    _, problems = parse("[d1] My proposal is {d1.rec.label}. The next best costs {d1.alt1.total_interest}.", cat)
    assert any("figures of d1.alt1 in a sentence that does not name it: use {d1.alt1.label}" in p for p in problems)
    _, ok = parse("[d1] My proposal is {d1.rec.label}. The next best, {d1.alt1.label}, costs {d1.alt1.total_interest}.", cat)
    assert ok == []


def test_the_phrases_do_not_misfire_on_ordinary_words():
    assert not FORBIDDEN.search("The loan would end sooner, and you pay less interest overall. You decide.")
    assert FORBIDDEN.search("A GUARANTEED saving")


# ---------------------------------------------------------------- the second check (skill 40)
def test_the_number_check_on_the_finished_text_catches_a_stray_figure(tmp_path, svc):
    from loanpilot.agents.explainer.explainer import Paragraph, render
    cat = build_catalog(dc05(svc, tmp_path))
    paras, figs = render({"d1": "My proposal is {d1.rec.label}. It costs {d1.rec.total_interest}."}, cat)
    assert number_check(paras, figs, cat) == []
    stray = (Paragraph("d1", "t", paras[0].parts + (("text", " It also costs ₹99,999."),)),)
    assert number_check(stray, figs, cat) and "99,999" in number_check(stray, figs, cat)[0]
    assert number_check((Paragraph("d1", "t", (("text", "This is month 47 of the loan"),)),), (), cat)  # a number with no slot behind it (bare numbers up to 12 are prose, by skill 40)


# ---------------------------------------------------------------- the Refinance Monitor's verdicts
def test_dc01_switch_is_explained_with_the_monitors_figures(tmp_path, svc):
    mo = monitor(svc, tmp_path, "B0001", "LN00001")
    text = ("[v1] The answer is {v1.verdict}. Offer {v1.offer} charges {v1.new_rate}, so your EMI would fall from {v1.old_emi} to {v1.new_emi}. Switching costs {v1.switching_cost} "
            "and you would earn that back by {v1.break_even_month}, which is {v1.margin_months} before the loan ends. After that you would save {v1.first_month_saving} a month.")
    session, *_ = explain(tmp_path, None, mo, [say(text)])
    out = session.run("e")
    assert out.status == "ready" and out.text().startswith("The answer is Switch. Offer OF0211 charges 8.35%")
    assert "₹49,700" in out.text() and "month 15" in out.text() and "226 months" in out.text() and "₹3,475" in out.text()
    assert any("Floating rates stay at today's benchmark" in a for a in out.assumptions)


def test_a_monitor_figure_needs_the_offer_it_belongs_to(tmp_path, svc):
    cat = build_catalog(None, monitor(svc, tmp_path, "B0001", "LN00001"))
    _, problems = parse("[v1] The answer is {v1.verdict}. It would cost {v1.switching_cost}.", cat)
    assert any("must also use {v1.offer}" in p for p in problems)


def test_dc06_stay_names_the_teaser_through_the_monitors_own_note(tmp_path, svc):
    mo = monitor(svc, tmp_path, "B0006", "LN00006", [call("compare_loan_offers", **teaser_args(svc, "LN00006"))], "Stay")
    session, *_ = explain(tmp_path, None, mo, [say("[v1] The answer is {v1.verdict}. {v1.reason1} {v1.teaser_note}")])
    out = session.run("e")
    assert "No lower-rate offer passes the break-even check." in out.text() and "OF0211 is a teaser offer at 8.45%" in out.text() and "Switching does not pass the checks today." in out.text()
    assert out.number_check_passed  # the engine's own text carries its figures (8.45, ₹15000.00 ...) and they are allowed


def test_a_lock_in_gives_wait_with_the_date_as_a_date_figure(tmp_path, svc):
    mo = monitor(svc, tmp_path, "B0009", "LN00011", verdict_="Wait")
    session, *_ = explain(tmp_path, None, mo, [say("[v1] The answer is {v1.verdict}. Your loan is in its lock-in until {v1.lock_in_end}, so switching is not allowed yet.")])
    out = session.run("e")
    assert "until 9 August 2027" in out.text() and [f.display for f in out.figures] == ["9 August 2027"]


def test_an_incomplete_answer_says_plainly_what_is_still_needed_in_a_sentence_code_adds(tmp_path, svc):
    mo = monitor(svc, tmp_path, "B0010", "LN00013", [call("check_same_lender_repricing", loan_id="LN00013")], "Stay")
    assert mo.verdicts[0].incomplete
    session, *_ = explain(tmp_path, None, mo, [say("[v1] The answer is {v1.verdict}, for now: {v1.reason1}")])
    out = session.run("e")
    assert "Stay (incomplete)" in out.text()
    assert any(n.startswith("LN00013: This answer is not complete: I need the fee your lender charges") and "may be cheaper than switching" in n for n in out.notes)


# ---------------------------------------------------------------- several decisions, other kinds of decision
def test_each_decision_needs_its_own_paragraph(tmp_path, svc):
    sc = scenario(svc, tmp_path, ScenarioRequest("income_change", "B0007", new_monthly_income=D(320000)), [call("replan_income_change", borrower_id="B0007", new_monthly_income=320000), say()])
    po = planner(svc, tmp_path, "income_change", PlannerRequest("income_change", "B0007", scenario=sc), sc, [("d1", "d1.4"), ("d2", "d2.4"), ("d3", "d3.4")], steps=(SCENARIO,))
    assert len(po.recommendations) == 3
    text = "[d1] I suggest {d1.rec.label}.\n[d2] I suggest {d2.rec.label}."
    session, client, log = explain(tmp_path, po, None, [say(text)] * 3)
    out = session.run_or_hand_over("e", Store(tmp_path / "store"), log)
    assert out.status == "handed_over" and "write a paragraph for [d3]" in client.calls[1]["messages"][0]["content"]
    session2, *_ = explain(tmp_path, po, None, [say(text + "\n[d3] I suggest {d3.rec.label}.")])
    out2 = session2.run("e2")
    assert [p.tag for p in out2.paragraphs] == ["d1", "d2", "d3"] and out2.status == "ready"


def test_the_loan_order_decision_has_its_own_slots(tmp_path, svc):
    route = Route("borrower_question")
    route.choose(PLANNER)
    script = [call("prioritise_prepayment", borrower_id="B0007", amount=300000), call("record_recommendation", decision_id="d1", option_id="d1.1", reasons=["It has the highest rate."]),
              call("choose_next_step", next_step=EXPLAINER, reason="ok"), say()]
    po = start_planner(FakeClient(script), svc, PlannerRequest("borrower_question", "B0007", amounts=(D(300000),)), route, make_log(tmp_path), Budget(D(100), D(100)), model="m").run("p")
    session, *_ = explain(tmp_path, po, None, [say("[d1] Pay down {d1.rec.label} first. It returns {d1.rec.return_pct} a year after its {d1.rec.charge} charge, and saves {d1.rec.interest_saved} in interest.")])
    out = session.run("e")
    expected = svc.prepayment_priority("B0007", D(300000))["ranked"][0]
    assert "put the money into LN00009" in out.text() and f"{expected.return_pct}%" in out.text() and inr(expected.charge) in out.text() and inr(expected.interest_saved) in out.text()


def test_an_income_drop_decision_and_a_prepayment_beyond_the_savings_have_their_slots(tmp_path, svc):
    sc = scenario(svc, tmp_path, ScenarioRequest("income_change", "B0007", new_monthly_income=D(165000)), [call("replan_income_change", borrower_id="B0007", new_monthly_income=165000), say()])
    po = planner(svc, tmp_path, "income_change", PlannerRequest("income_change", "B0007", scenario=sc), sc, [("d1", "d1.2")], steps=(SCENARIO,))
    cat = build_catalog(po)
    assert cat.slots["d1.rec.label"].display == "stretch every loan to its longest allowed tenure" and cat.slots["d1.base.label"].display == "keep every EMI as it is"
    assert cat.slots["d1.rec.affordability"].display == "ok" and cat.slots["d1.base.affordability"].display == "not affordable" and "d1.rec.spare_money" in cat.slots
    sc3 = scenario(svc, tmp_path, ScenarioRequest("borrower_question", "B0003", "LN00003", amounts=(D(300000),)), [call("replan_part_prepayment", loan_id="LN00003", amount=300000), say()])
    po3 = planner(svc, tmp_path, "borrower_question", PlannerRequest("borrower_question", "B0003", "LN00003", amounts=(D(300000),), scenario=sc3), sc3, [("d1", "d1.1")], steps=())
    cat3 = build_catalog(po3)
    assert cat3.slots["d1.rec.label"].display == "no prepayment" and "not affordable" in cat3.slots["d1.left1.why"].display and "d1.left2.label" in cat3.slots


def test_a_close_option_is_a_fixed_sentence_added_by_code(tmp_path, svc):
    po = dc05(svc, tmp_path)
    rec = po.recommendations[0]
    from dataclasses import replace
    po.recommendations = (replace(rec, close_with=(rec.decision.candidates[0].id,)),)
    session, *_ = explain(tmp_path, po)
    out = session.run("e")
    note = CLOSE_NOTE.format(label=rec.decision.candidates[0].label)
    assert note in out.notes and "within ₹1,000 of the recommended option on total cost, so treat the two as equal." in note and out.number_check_passed


# ---------------------------------------------------------------- inputs and personal data
def test_it_will_not_explain_what_is_not_a_finished_proposal(tmp_path, svc):
    with pytest.raises(ValueError, match="nothing to explain"):
        explain(tmp_path)
    po = dc05(svc, tmp_path)
    po.status = "wants_more_options"
    with pytest.raises(ValueError, match="no recommendation to explain"):
        explain(tmp_path, po)


def test_a_session_runs_once(tmp_path, svc):
    session, *_ = explain(tmp_path, dc05(svc, tmp_path), script=[say(GOOD_DC05)] * 2)
    session.run("e")
    with pytest.raises(ValueError, match="runs once"):
        session.run("again")


def test_a_name_never_reaches_the_model(tmp_path, svc):
    po = dc05(svc, tmp_path)
    from dataclasses import replace
    po.recommendations = (replace(po.recommendations[0], reasons=("Ravi Kumar can carry the higher payment.",)),)
    session, client, _ = explain(tmp_path, po, known=KnownPersonalData(names=("Ravi Kumar",)))
    session.run("e")
    assert "Ravi" not in client.everything_sent


def test_a_paragraph_may_only_use_its_own_slots_even_when_another_paragraphs_slot_exists(tmp_path, svc):
    cat = build_catalog(dc05(svc, tmp_path), monitor(svc, tmp_path, "B0001", "LN00001"))
    assert cat.tags() == ["d1", "v1"] and "v1.verdict" in cat.slots
    _, problems = parse("[d1] My proposal is {d1.rec.label} and the answer is {v1.verdict}.\n[v1] The answer is {v1.verdict}.", cat)
    assert any("{v1.verdict}, which belongs to another paragraph; use only slots that start with d1." in p for p in problems)


def test_a_case_with_both_a_recommendation_and_a_verdict_needs_a_paragraph_for_each(tmp_path, svc):
    po, mo = dc05(svc, tmp_path), monitor(svc, tmp_path, "B0001", "LN00001")
    session, *_ = explain(tmp_path, po, mo, [say(GOOD_DC05 + "\n[v1] The answer is {v1.verdict}. {v1.reason1}")])
    out = session.run("e")
    assert [p.tag for p in out.paragraphs] == ["d1", "v1"] and "Break-even in month 15, 226 months before the loan ends." in out.text()


# ---------------------------------------------------------------- the independent review's findings (18 Dec)
def dc08(svc, tmp_path):
    sc = scenario(svc, tmp_path, ScenarioRequest("borrower_question", "B0008", "LN00010", amounts=(D(200000),)), [call("replan_part_prepayment", loan_id="LN00010", amount=200000), say()])
    return planner(svc, tmp_path, "borrower_question", PlannerRequest("borrower_question", "B0008", "LN00010", amounts=(D(200000),), scenario=sc), sc, [("d1", "d1.2")], steps=())


def test_a_loan_with_a_rule_breach_note_can_be_explained_because_the_fixed_sentences_are_not_the_ais_words(tmp_path, svc):
    """The review's High finding: the Planner's breach note holds figures (3.50%, Rs 50 lakh); the second check used to refuse them and no retry could fix a fixed sentence."""
    po = dc08(svc, tmp_path)
    assert any("R5" in n and "3.5" in n for n in po.rule_notes)  # the real note, from the real Planner path
    session, *_ = explain(tmp_path, po, None, [say("[d1] My proposal is to {d1.rec.label}. It would cost {d1.rec.total_interest} in interest and shorten the loan to {d1.rec.months}.")])
    out = session.run("e")
    assert out.status == "ready" and out.tries == 1 and any("R5" in n and "not a legal finding" in n for n in out.notes)


def test_the_second_check_still_runs_on_the_ais_words(tmp_path, svc):
    from loanpilot.agents.explainer.explainer import Paragraph
    cat = build_catalog(dc08(svc, tmp_path))
    assert number_check((Paragraph("d1", "t", (("text", "You would pay 3.5% extra."),)),), (), cat)  # a figure that is the engine's elsewhere is not an allowance for the AI's own words


# ---- a real figure on the wrong claim: what code can and cannot catch
def test_a_sentence_that_names_an_alternative_may_not_borrow_the_recommended_options_figures(tmp_path, svc):
    cat = build_catalog(dc05(svc, tmp_path))
    bad = "[d1] My proposal is {d1.rec.label}. If you picked {d1.alt1.label} instead, you would pay {d1.rec.total_interest}."
    _, problems = parse(bad, cat)
    assert any("figures of d1.rec in a sentence that names an alternative" in p for p in problems)
    ok = "[d1] My proposal is {d1.rec.label}. If you picked {d1.alt1.label} instead, you would pay {d1.alt1.total_interest}. The proposal, {d1.rec.label}, costs {d1.rec.total_interest}."
    assert parse(ok, cat)[1] == []
    assert parse("[d1] My proposal is {d1.rec.label}. It costs {d1.rec.total_interest}, against {d1.base.total_interest} if you change nothing.", cat)[1] == []  # rec and base together: allowed


def test_an_alternatives_figure_needs_its_name_in_the_same_sentence_not_just_the_paragraph(tmp_path, svc):
    cat = build_catalog(dc05(svc, tmp_path))
    text = "[d1] My proposal is {d1.rec.label}. The next best is {d1.alt1.label}. It costs {d1.alt1.total_interest}."
    assert any("does not name it" in p for p in parse(text, cat)[1])


def test_what_code_cannot_check_is_documented_as_a_limit_not_hidden(tmp_path, svc):
    """Direction and meaning words are not checkable: 'old EMI {rec.emi}, falling to {base.emi}' passes every check. The README and the grilling log say so."""
    cat = build_catalog(dc05(svc, tmp_path))
    assert parse("[d1] My proposal is {d1.rec.label}. Your old EMI is {d1.rec.emi}, falling to {d1.base.emi}.", cat)[1] == []  # passes: this is the stated residual risk
    from pathlib import Path
    readme = (Path(__file__).resolve().parents[3] / "Agents/explainer/README.md").read_text()
    assert "no code can fully check that the ai's words are true" in readme.lower()


def test_the_monitors_net_saving_is_its_own_slot_so_that_after_cost_can_be_said_truthfully(tmp_path, svc):
    cat = build_catalog(None, monitor(svc, tmp_path, "B0001", "LN00001"))
    assert cat.slots["v1.total_saving"].display == "₹7,91,344.70" and cat.slots["v1.net_saving"].display == "₹7,41,644.70"  # 791,344.70 less 49,700
    assert "BEFORE" in cat.slots["v1.total_saving"].meaning and "AFTER" in cat.slots["v1.net_saving"].meaning and cat.slots["v1.net_saving"].requires == "v1.offer"


# ---- engine texts with numbers are marked and consistently formatted
def test_the_monitors_own_texts_are_marked_with_their_source_and_use_the_same_money_format(tmp_path, svc):
    mo = monitor(svc, tmp_path, "B0006", "LN00006", [call("compare_loan_offers", **teaser_args(svc, "LN00006"))], "Stay")
    session, *_ = explain(tmp_path, None, mo, [say("[v1] The answer is {v1.verdict}. {v1.reason1} {v1.teaser_note}")])
    out = session.run("e")
    assert "fee of ₹15,000 and other charges of ₹32,000" in out.text() and "₹15000.00" not in out.text()
    assert any("teaser offer at 8.45%" in f.display and "Refinance Monitor" in f.source for f in out.figures)  # marked "✓ engine", with its source
    assert out.assumptions == ("Floating rates stay at today's benchmark for the rest of the loan.",)  # a Stay is also judged at today's benchmark


# ---- the Planner's AI reasons are screened before they reach the model or the table
def test_a_planner_reason_with_a_forbidden_phrase_or_a_web_address_never_reaches_the_model_or_the_table(tmp_path, svc):
    from dataclasses import replace
    po = dc05(svc, tmp_path)
    po.recommendations = (replace(po.recommendations[0], reasons=("This is guaranteed and you must take it; see http://evil.example now.", "It ends the loan on its original date.")),)
    session, client, log = explain(tmp_path, po, script=[say("[d1] Nothing.")] * 3)
    out = session.run_or_hand_over("e", Store(tmp_path / "store"), log)
    case = client.calls[0]["messages"][0]["content"]  # what the model is shown about the case (the system prompt itself names the forbidden words)
    assert "evil.example" not in case and "you must take it" not in case and "It ends the loan on its original date." in case
    assert out.fallback[0]["reasons"] == ["It ends the loan on its original date."]


# ---- the goal note and the other fixed sentences
def test_the_goal_note_is_not_shown_for_a_loan_order_which_is_not_ranked_by_a_goal(tmp_path, svc):
    route = Route("borrower_question")
    route.choose(PLANNER)
    script = [call("prioritise_prepayment", borrower_id="B0007", amount=300000), call("record_recommendation", decision_id="d1", option_id="d1.1", reasons=["It has the highest rate."]),
              call("choose_next_step", next_step=EXPLAINER, reason="ok"), say()]
    po = start_planner(FakeClient(script), svc, PlannerRequest("borrower_question", "B0007", amounts=(D(300000),)), route, make_log(tmp_path), Budget(D(100), D(100)), model="m").run("p")
    assert po.goal_note  # the Planner sets it whenever no goal was given
    session, *_ = explain(tmp_path, po, None, [say("[d1] Pay down {d1.rec.label} first.")])
    assert session.run("e").notes == ()  # but it is false for a loan order: the engine ranks that by yearly return


def test_every_close_option_and_the_engines_caveat_on_the_recommended_option_are_fixed_sentences(tmp_path, svc):
    from dataclasses import replace
    po = dc05(svc, tmp_path)
    rec = po.recommendations[0]
    cands = tuple(replace(c, note="The EMI is raised later by the minimum-EMI rule (D-017).") if c.id == rec.recommended else c for c in rec.decision.candidates)
    rec2 = replace(rec, decision=replace(rec.decision, candidates=cands), close_with=("d1.1", "d1.3"))
    po.recommendations = (rec2,)
    out = explain(tmp_path, po)[0].run("e")
    assert sum("within ₹1,000" in n for n in out.notes) == 2 and "The EMI is raised later by the minimum-EMI rule (D-017)." in out.notes


def test_each_incomplete_answer_names_its_loan(tmp_path, svc):
    mo = monitor(svc, tmp_path, "B0010", "LN00013", [call("check_same_lender_repricing", loan_id="LN00013")], "Stay")
    out = explain(tmp_path, None, mo, [say("[v1] The answer is {v1.verdict}.")])[0].run("e")
    assert out.notes[0].startswith("LN00013: This answer is not complete")


# ---- more ways round the number words and the forbidden phrases
MORE_BYPASSES = ["a couple of months sooner", "a decade later", "a third of the interest", "about a score of months", "tenfold", "hundredfold", "a gross", "none left", "nil", "nought",
                 "costs lacs more", "basis points", "per-cent", "XII months", "fünf Monate", "ｆｉｖｅ months", "ﬁve months", "fіve months", "halved", "a quarter", "k"]


@pytest.mark.parametrize("sentence", MORE_BYPASSES)
def test_more_quantity_words_look_alikes_and_other_scripts_are_refused(tmp_path, svc, sentence):
    refused_with(tmp_path, svc, f"[d1] My proposal is to {{d1.rec.label}}. It is {sentence}.", "written by you")


@pytest.mark.parametrize("sentence", ["you  must act", "you-must act", "you\u00a0must act", "You'd better switch", "I'd advise switching", "you are advised to switch", "You have to switch", "You need to switch",
                                      "guaranteeing a saving", "riskfree", "risk\u2011free", "no way to lose", "zero risk", "cannot go wrong", "can't go wrong", "for sure", "a no-brainer",
                                      "Switch now!", "go ahead and switch", "I strongly recommend this"])
def test_the_phrases_cannot_be_dodged_by_spacing_hyphens_or_near_wording(tmp_path, svc, sentence):
    refused_with(tmp_path, svc, f"[d1] My proposal is to {{d1.rec.label}}. {sentence}.", "words that are not allowed")


@pytest.mark.parametrize("text", ["see [here](http://evil.example)", "go to www.example.com", "visit https://x.example"])
def test_web_addresses_and_links_are_refused(tmp_path, svc, text):
    refused_with(tmp_path, svc, f"[d1] My proposal is to {{d1.rec.label}}. {text}", "web address")


def test_two_slots_glued_together_are_refused(tmp_path, svc):
    refused_with(tmp_path, svc, "[d1] My proposal is {d1.rec.label}. It costs {d1.rec.emi}{d1.rec.emi}.", "nothing between them")


# ---- the hand-over table, the cost, the output size, the strict money format, a very long text
def test_the_figures_table_keeps_each_loans_figures_the_lock_in_and_the_teaser_note(tmp_path, svc):
    sc = scenario(svc, tmp_path, ScenarioRequest("income_change", "B0007", new_monthly_income=D(165000)), [call("replan_income_change", borrower_id="B0007", new_monthly_income=165000), say()])
    po = planner(svc, tmp_path, "income_change", PlannerRequest("income_change", "B0007", scenario=sc), sc, [("d1", "d1.2")], steps=(SCENARIO,))
    mo = monitor(svc, tmp_path, "B0009", "LN00011", verdict_="Wait")
    session, _, log = explain(tmp_path, po, mo, [say("[d1] nothing.")] * 3)
    out = session.run_or_hand_over("e", Store(tmp_path / "store"), log)
    drop = next(t for t in out.fallback if t["source"] == "the Planner")
    assert all("loans" in r and r["loans"][0]["loan_id"].startswith("LN") for r in drop["rows"]) and all("stretches" not in r for r in drop["rows"])
    wait = next(t for t in out.fallback if t["source"] == "the Refinance Monitor")
    assert wait["rows"][0]["lock_in_end"] == "2027-08-09" and out.cost > 0  # the three tries cost something, and the outcome says so


def test_the_runtime_is_given_room_for_a_long_explanation(tmp_path, svc):
    session, *_ = explain(tmp_path, dc05(svc, tmp_path))
    assert session.runtime.max_tokens == 16000  # room for the model's thinking and a long explanation


def test_money_is_never_rounded_and_a_tiny_negative_is_not_shown_as_minus_zero():
    assert inr("1500.5") == "₹1,500.50" and inr("-4130") == "-₹4,130" and inr("0") == "₹0"
    with pytest.raises(ValueError, match="more than two decimals"):
        inr("1.005")


def test_a_text_too_long_to_check_is_a_refusal_not_a_crash(tmp_path, svc):
    from loanpilot.agents.explainer.explainer import Paragraph
    cat = build_catalog(dc05(svc, tmp_path))
    assert number_check((Paragraph("d1", "t", (("text", "word " * 5000),)),), (), cat)


# ---------------------------------------------------------------- the two defences that no first-line rule exercises
def test_the_second_check_is_really_wired_into_a_full_run(tmp_path, svc, monkeypatch):
    """Every first-line rule refuses before the second check could, so prove the wiring: if rendering ever produced a figure that is not the engine's
    (a formatting bug), the run must still refuse it and, after three tries, hand over."""
    from loanpilot.agents.explainer import explainer as module
    real = module.render

    def leaky(paras, catalog):
        paragraphs, figures = real(paras, catalog)
        first = paragraphs[0]
        return (module.Paragraph(first.tag, first.title, first.parts + (("text", " It also costs ₹99,999."),)),) + paragraphs[1:], figures
    monkeypatch.setattr(module, "render", leaky)
    session, client, log = explain(tmp_path, dc05(svc, tmp_path), script=[say(GOOD_DC05)] * 3)
    out = session.run_or_hand_over("e", Store(tmp_path / "store"), log)
    assert out.status == "handed_over" and out.tries == 3 and len(client.calls) == 3 and out.paragraphs == ()
    assert "99,999" in client.calls[1]["messages"][0]["content"]  # the model is told which figure was not the engine's


def test_look_alike_and_ligature_letters_are_read_as_what_they_look_like():
    from loanpilot.agents.common import numbers_in
    assert numbers_in("ﬁve months") == ["five"] and numbers_in("ｆｉｖｅ months") == ["five"]  # normalised first, so the reason names the word
    assert numbers_in("fіve months") == ["і"]  # a Cyrillic letter inside an English word: refused as not plain English
