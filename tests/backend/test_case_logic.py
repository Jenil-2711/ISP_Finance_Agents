"""The logic behind screens 4 to 8 (src/loanpilot/screens/case-logic.js), tested on its own through Node: no page, no server.

It turns the saved case and its raw trace into what the five case pages show. It never calculates; these tests check that it labels, groups and decides correctly,
and that every figure it shows is the engine's text, unchanged."""

import json
import shutil
import subprocess

import pytest

from loanpilot.backend.app import WEB

NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="Node is not installed")


def run(script: str):
    out = subprocess.run([NODE, "-e", "const L=require('./case-logic.js');" + script], cwd=WEB, capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def call(expr: str):
    return run(f"console.log(JSON.stringify({expr}))")


# ================================================================ what the case is about
@pytest.mark.parametrize("case,expected", [
    ({"event_type": "rate_change", "loan_id": "LN00005", "detail": {"effective_date": "2026-12-04"}}, "Rate change of 4 Dec 2026 on LN00005"),
    ({"event_type": "rate_change", "loan_id": None, "detail": {}}, "Rate change of a date not given"),
    ({"event_type": "income_change", "detail": {"new_monthly_income": "120000"}}, "Income changed to ₹1,20,000 a month"),
    ({"event_type": "bonus", "loan_id": "LN00004", "detail": {"amount": "200000"}}, "A bonus of ₹2,00,000 on LN00004"),
    ({"event_type": "new_offer", "loan_id": "LN00001", "detail": {}}, "Switch or stay for LN00001"),
    ({"event_type": "borrower_question", "detail": {"topic": "loan_order", "amount": "300000"}}, "Which loan first, with ₹3,00,000"),
    ({"event_type": "borrower_question", "loan_id": "LN00002", "detail": {"topic": "refinance"}}, "Switch or stay for LN00002"),
    ({"event_type": "borrower_question", "detail": {}}, "A question"),
    ({"event_type": "letter_uploaded", "detail": {}}, "Letter uploaded"),
])
def test_a_case_is_described_in_words_with_the_engines_figures(case, expected):
    assert call(f"L.eventLabel({json.dumps(case)})") == expected


def test_text_in_a_case_is_never_turned_into_markup():
    label = call("L.eventLabel({event_type:'bonus',loan_id:'LN1',detail:{amount:'<img src=x onerror=alert(1)>'}})")
    assert "<" not in label  # a figure that is not a number is escaped, not trusted


# ================================================================ the five pages of a case, and which have something to show
def nav(case, extra):
    return {i["key"]: i for i in call(f"L.caseNav({json.dumps(case)}, {json.dumps(extra)})")}


def test_only_the_pages_with_something_to_show_are_open():
    base = {"case_id": "CASE-0003", "proposal": None}
    running = nav(base, {})
    assert [k for k, i in running.items() if i["enabled"]] == ["trace"]  # a case that has only just started
    assert all(i["href"] == f"#/{k}/CASE-0003" for k, i in running.items())
    assert running["scenarios"]["why"] and running["refinance"]["why"] and running["approval"]["why"]  # a closed page says why

    rate = nav({**base, "proposal": {"options": ["a"]}}, {"scenarios": {"options": [{"name": "x"}]}, "paragraph_parts": [], "monitor": {"verdicts": []}})
    assert {k for k, i in rate.items() if i["enabled"]} == {"trace", "scenarios", "explanation", "approval"}  # a rate change: no switch-or-stay answer

    offer = nav({**base, "proposal": {"options": ["a"]}}, {"scenarios": None, "paragraph_parts": [], "monitor": {"verdicts": [{"verdict": "Switch"}]}})
    assert {k for k, i in offer.items() if i["enabled"]} == {"trace", "refinance", "explanation", "approval"}  # a switch question: no scenarios

    stopped = nav(base, {"engine_figures": [{"title": "t", "rows": []}], "handover": {"reason": "x"}})
    assert {k for k, i in stopped.items() if i["enabled"]} == {"trace", "explanation"}  # an explanation that failed the check: only the engine's figures to read, nothing to approve


# ================================================================ the live trace: raw events in, steps out
def ev(seq, kind, at, **rest):
    return {"seq": seq, "kind": kind, "at": at, **rest}


FULL = [
    ev(1, "case_state", "2026-12-19T10:00:00+00:00", **{"from": None, "to": "new", "by": "system", "note": "case opened"}),
    ev(2, "case_state", "2026-12-19T10:00:01+00:00", **{"from": "new", "to": "analysing", "by": "system", "note": "analysis started"}),
    ev(3, "step", "2026-12-19T10:00:01+00:00", step="monitor", status="started"),
    ev(4, "model_call", "2026-12-19T10:00:01+00:00", agent="monitor"),
    ev(5, "tool_call", "2026-12-19T10:00:02+00:00", agent="monitor", tool="scan_better_offers", arguments={"loan_id": "LN00001"}),
    ev(6, "tool_result", "2026-12-19T10:00:03+00:00", agent="monitor", tool="scan_better_offers", result={"scan": {"candidates": []}}),
    ev(7, "tool_call", "2026-12-19T10:00:03+00:00", agent="monitor", tool="record_verdict", arguments={"verdict": "Switch"}),
    ev(8, "tool_error", "2026-12-19T10:00:03+00:00", agent="monitor", tool="record_verdict", error="refused: not the engine's verdict"),
    ev(9, "blocked", "2026-12-19T10:00:03+00:00", agent="monitor", tool="scan_better_offers", found=["ignore the rules"]),
    ev(10, "answer", "2026-12-19T10:00:04+00:00", agent="monitor", text="done", cost="0.0001"),
    ev(11, "step", "2026-12-19T10:00:04+00:00", step="monitor", status="done"),
    ev(12, "cost", "2026-12-19T10:00:04+00:00", run_total="0.0001", day_total="0.0002", cap_per_run="2", cap_per_day="20", currency="rupees"),
    ev(13, "step", "2026-12-19T10:00:05+00:00", step="explainer", status="started"),
    ev(14, "step", "2026-12-19T10:00:07+00:00", step="explainer", status="done"),
    ev(15, "number_check", "2026-12-19T10:00:07+00:00", passed=True, problems=[]),
    ev(16, "case_state", "2026-12-19T10:00:07+00:00", **{"from": "analysing", "to": "waiting_for_approval", "by": "agent", "note": "proposal ready"}),
]


def test_the_raw_events_become_steps_with_their_tools_in_order():
    g = call(f"L.groupTrace({json.dumps(FULL)})")
    assert len(g["runs"]) == 1 and g["lastSeq"] == 16
    steps = g["runs"][0]["steps"]
    assert [(s["step"], s["label"], s["status"]) for s in steps] == [("monitor", "Refinance Monitor", "done"), ("explainer", "Explainer", "done")]
    monitor = steps[0]
    assert monitor["models"] == 1 and monitor["answer"] == {"text": "done", "cost": "0.0001"}
    ok, refused = monitor["tools"]
    assert (ok["name"], ok["status"], ok["result"]) == ("scan_better_offers", "ok", {"scan": {"candidates": []}})  # the engine's result, untouched, waiting to be shown on demand
    assert (refused["name"], refused["status"], refused["error"]) == ("record_verdict", "refused", "refused: not the engine's verdict")
    assert monitor["blocked"] == [{"tool": "scan_better_offers", "reasons": ["ignore the rules"]}]  # text aimed at the AI is marked as blocked
    assert g["runs"][0]["numberCheck"] == {"passed": True, "problems": [], "at": "2026-12-19T10:00:07+00:00"}
    assert g["cost"]["run_total"] == "0.0001" and g["cost"]["currency"] == "rupees"
    assert [s["to"] for s in g["states"]] == ["new", "analysing", "waiting_for_approval"]


def test_a_step_cut_off_by_a_hand_over_is_marked_stopped_and_a_resume_starts_a_new_run():
    events = FULL[:3] + [
        ev(4, "case_state", "2026-12-19T10:01:00+00:00", **{"from": "analysing", "to": "handed_over", "by": "system", "note": "needs the return"}),
        ev(5, "case_state", "2026-12-19T10:02:00+00:00", **{"from": "handed_over", "to": "analysing", "by": "person", "note": "resumed"}),
        ev(6, "step", "2026-12-19T10:02:00+00:00", step="scenario", status="started"),
    ]
    g = call(f"L.groupTrace({json.dumps(events)})")
    assert len(g["runs"]) == 2
    assert g["runs"][0]["steps"][0]["status"] == "stopped" and g["runs"][1]["steps"][0]["step"] == "scenario" and g["runs"][1]["steps"][0]["status"] == "running"


def test_the_same_events_in_any_chunking_give_the_same_trace():
    """The live stream delivers events one by one, possibly again after a reconnect: grouping all of them at once and piece by piece must agree."""
    whole = call(f"L.groupTrace({json.dumps(FULL)})")
    pieces = run(f"const e={json.dumps(FULL)}; let last; for (let i=1;i<=e.length;i++) last=L.groupTrace(e.slice(0,i)); console.log(JSON.stringify(last))")
    assert whole == pieces


def test_a_trace_with_nothing_in_it_yet_is_empty_not_an_error():
    g = call("L.groupTrace([])")
    assert g["runs"] == [] and g["states"] == [] and g["lastSeq"] == 0 and g["cost"] is None
    assert call("L.groupTrace([{seq:1,kind:'tool_call',at:'x',agent:'monitor',tool:'t'}])")["runs"][0]["steps"] == []  # a tool call with no step open is ignored, not a crash


def test_time_between_events_and_the_cost_bar_width():
    assert call("[L.seconds('2026-12-19T10:00:01+00:00','2026-12-19T10:00:04+00:00'), L.seconds('x','y'), L.seconds('2026-12-19T10:00:04+00:00','2026-12-19T10:00:01+00:00')]") == [3, None, 0]
    assert call("[L.share('0.5','2'), L.share('3','2'), L.share('-1','2'), L.share('x','2'), L.share('1','0'), L.share('0.000090','2')]") == ["25.0", "100.0", "0.0", "0.0", "0.0", "0.0"]  # always a width between 0 and 100


# ================================================================ figures: the engine's text, labelled, never changed
def test_an_options_figures_are_labelled_and_written_the_same_way_as_everywhere_else():
    rows = call("L.figureRows({emi:'31361.24', months:'171', end_date:'2041-03-05', total_interest:'2320968.92', extra_cost:'0', affordability:'ok', stretches:true, loans:[{emi:'1'}], unknown_key:'9'})")
    assert [(r["label"], r["text"]) for r in rows] == [("EMI", "₹31,361.24"), ("Months left", "171"), ("Last EMI", "5 Mar 2041"), ("Interest to pay", "₹23,20,968.92"), ("Charges now", "₹0"),
                                                       ("Affordability", "Ok"), ("Stretches the tenure", "Yes")]  # a list or an unknown figure is left out, never guessed at
    assert [r["value"] for r in rows][:3] == ["31361.24", "171", "2041-03-05"]  # and the original text is kept beside it


def test_a_change_from_the_base_case_is_written_with_its_sign_and_zero_is_no_change():
    assert call("[L.signed('-432647.40'), L.signed('3136.13'), L.signed('0.00'), L.signed(-28,'months'), L.signed(10,'months'), L.signed(0,'months'), L.signed(null), L.signed('abc<b>')]") == [
        "-₹4,32,647.40", "+₹3,136.13", "no change", "-28 months", "+10 months", "no change", "—", "abc&lt;b&gt;"]


def test_the_scenarios_are_split_into_choices_and_what_ifs_with_the_base_case_first():
    options = [{"source": "replan_rate_change", "name": "c1"}, {"source": "run_standard_scenarios", "name": "EMI +10%"}, {"source": "run_standard_scenarios", "name": "base case"},
               {"source": "replan_rate_change", "name": "c2"}, {"source": "run_custom_scenario", "name": "mine"}]
    split = call(f"L.splitScenarios({json.dumps(options)})")
    assert [o["name"] for o in split["choices"]] == ["c1", "c2"] and [o["name"] for o in split["whatIf"]] == ["base case", "EMI +10%", "mine"]


# ================================================================ approval: only a person, only when the numbers were verified
def decision(case, extra=None):
    return call(f"L.decisionState({json.dumps(case)}, {json.dumps(extra or {})})")


def test_a_verified_proposal_can_be_approved_and_an_unverified_one_only_rejected():
    waiting = {"state": "waiting_for_approval", "proposal": {"recommended": "a", "options": ["a", "b", "c"], "numbers_verified": True}}
    s = decision(waiting)
    assert (s["mode"], s["canApprove"], s["recommended"], s["others"], s["why"]) == ("waiting", True, "a", ["b", "c"], "")
    bad = decision({**waiting, "proposal": {**waiting["proposal"], "numbers_verified": False}})
    assert bad["mode"] == "waiting" and bad["canApprove"] is False and "cannot be approved" in bad["why"]  # the page says why, and offers rejection only
    unknown = decision({**waiting, "proposal": {**waiting["proposal"], "numbers_verified": "yes"}})
    assert unknown["canApprove"] is False  # only a true boolean counts, as in the case rules


def test_a_decided_case_shows_its_record_and_a_case_with_no_proposal_has_nothing_to_decide():
    for state in ("approved", "changed", "rejected"):
        assert decision({"state": state, "proposal": {"recommended": "a", "options": ["a"], "numbers_verified": True}})["mode"] == "decided"
    assert decision({"state": "analysing", "proposal": None})["mode"] == "none" and decision({"state": "handed_over", "proposal": None})["mode"] == "none"
    assert decision({"state": "handed_over", "proposal": {"recommended": "a", "options": ["a"], "numbers_verified": True}})["canApprove"] is False  # not waiting: cannot be approved


# ================================================================ what a person must give when a case stops
def test_each_need_becomes_the_right_form():
    case = {"borrower_id": "B0004", "loan_id": "LN00004"}
    extra = {"needs": [{"kind": "investment_return", "what": "the return", "why": "w"}, {"kind": "conversion_fee", "what": "the fee", "why": "w"}, {"kind": "event_detail", "what": "a date", "why": "w"}]}
    forms = call(f"L.needForms({json.dumps(case)}, {json.dumps(extra)})")
    assert [f["kind"] for f in forms] == ["investment_return", "conversion_fee", "event_detail"] and all(f["borrower_id"] == "B0004" and f["loan_id"] == "LN00004" for f in forms)
    assert call(f"L.needForms({json.dumps(case)}, {{}})") == [] and call(f"L.needForms({json.dumps(case)}, null)") == []  # a failure has nothing to type


def test_a_long_engine_result_is_cut_only_when_very_long_and_says_so():
    short = call("L.prettyJson({a:1,b:[1,2]})")
    assert short["cut"] == 0 and json.loads(short["text"]) == {"a": 1, "b": [1, 2]}  # exactly the engine's result, readable
    long = call("L.prettyJson({rows: Array.from({length: 4000}, (_, i) => ({month: i, balance: '123456.78'}))}, 1000)")
    assert len(long["text"]) == 1000 and long["cut"] > 0


def test_the_state_words_cover_every_state_a_case_can_be_in():
    from loanpilot.workflow.cases import TRANSITIONS

    states = list(TRANSITIONS)  # every state the case machine knows, so a new one cannot be missed on the screens
    words = call("L.STATE_TEXT")
    assert set(words) == set(states) and all(words[s] for s in states)
    tones = call("L.STATE_TONE")
    assert tones["approved"] == "ok" and tones["rejected"] == "bad" and tones["handed_over"] == "warn" and tones["paused"] == "warn"
