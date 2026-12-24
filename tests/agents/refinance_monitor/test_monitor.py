"""The Refinance Monitor (plan item 4.4), tested on the fake client: no internet, no real AI.

Outside behaviour: given these scripted tool calls, this verdict (the engine's), this refusal, this stop. The expected answers come from the
engine's own results and the role card's list: DC01 (switch), DC02 (stay), DC06 (teaser cheapest), a lock-in (Wait), a missing fee (asks)."""

import json
from datetime import date
from decimal import Decimal

import pytest

from loanpilot.agent import Budget, RunLog
from loanpilot.agents.refinance_monitor import MonitorRequest, start_monitor
from loanpilot.llm import FakeClient, LLMResponse, ToolCall, Usage
from loanpilot.role_cards import allowed_tools
from loanpilot.service import LoanPilotService
from loanpilot.store import KnownPersonalData, Store

D = Decimal


@pytest.fixture()
def svc():
    return LoanPilotService()


def call(name, **args):
    return LLMResponse(tool_calls=(ToolCall(f"c-{name}", name, args),), usage=Usage(10, 5), stop_reason="tool_use")


def say(text="done"):
    return LLMResponse(text=text, usage=Usage(10, 5))


def verdict(loan, v):
    return call("record_verdict", loan_id=loan, verdict=v)


def monitor(tmp_path, svc, request, script, cap=D(100), known=KnownPersonalData()):
    client = FakeClient(script)
    log = RunLog(tmp_path / "log.jsonl", known)
    return start_monitor(client, svc, request, log, Budget(cap, cap), known, model="m"), client, log


def question(borrower, loan):
    return MonitorRequest("borrower_question", borrower, loan, question="should I switch?")


def evidence(loan):
    return [call("scan_better_offers", loan_id=loan), call("check_rules", loan_id=loan)]


def error_text(client, n):
    block = client.calls[n]["messages"][-1]["content"][0]
    assert block.get("is_error")
    return block["content"]


def teaser_args(svc, loan):
    pos = svc.position(loan)
    b = svc.borrower_row(svc.borrower_of(loan))
    return dict(amount=float(pos.balance), months=pos.original_tenure_months - pos.emis_paid, loan_type=pos.loan_type, credit_score=int(b["credit_score"]), balance_transfer=True)


# ---------------------------------------------------------------- the tools
def test_the_monitor_gets_exactly_the_tools_on_its_role_card(tmp_path, svc):
    session, *_ = monitor(tmp_path, svc, question("B0001", "LN00001"), [say()])
    assert session.runtime.registry.names() == sorted(allowed_tools("refinance-monitor"))
    assert "replan_part_prepayment" not in session.runtime.registry.names() and "run_standard_scenarios" not in session.runtime.registry.names()


# ---------------------------------------------------------------- DC01: a switch that pays
def test_dc01_gives_switch_with_an_early_break_even_month_and_the_engines_own_words(tmp_path, svc):
    session, *_ = monitor(tmp_path, svc, question("B0001", "LN00001"), [*evidence("LN00001"), call("compare_loan_offers", **teaser_args(svc, "LN00001")), verdict("LN00001", "Switch"), say()])
    out = session.run("m1")
    (v,) = out.verdicts
    scan = svc.better_offers("LN00001")["scan"]
    best = scan.candidates[0]
    assert out.status == "ready" and v.verdict == "Switch" and v.best_offer["offer_id"] == best.offer_id == "OF0211"
    assert v.best_offer["break_even"]["break_even_month"] == 15 and v.reasons[0] == "Break-even in month 15, 226 months before the loan ends."
    assert v.best_offer["margin"]["margin_months"] == 226 and "not an offer" in v.estimate
    assert any("teaser" in r for r in v.reasons)  # the best offer is OF0211, a teaser: flagged
    assert out.what_changed == () and out.needs == ()


# ---------------------------------------------------------------- DC02: stay
def test_dc02_gives_stay_because_little_time_is_left(tmp_path, svc):
    session, *_ = monitor(tmp_path, svc, question("B0002", "LN00002"), [*evidence("LN00002"), verdict("LN00002", "Stay"), say()])
    (v,) = session.run("m2").verdicts
    assert v.verdict == "Stay" and v.reasons == ("Only 11 months left; refinancing rarely pays this late.",) and v.best_offer is None


# ---------------------------------------------------------------- DC06: the teaser is cheapest
def test_dc06_names_the_teaser_and_still_says_stay(tmp_path, svc):
    session, client, *_ = monitor(tmp_path, svc, question("B0006", "LN00006"), [*evidence("LN00006"), verdict("LN00006", "Stay"), call("compare_loan_offers", **teaser_args(svc, "LN00006")),
                                                                               verdict("LN00006", "Stay"), say()])
    out = session.run("m3")
    assert "call compare_loan_offers" in error_text(client, 3)  # offers were checked and none passed: the teaser must not be missed
    (v,) = out.verdicts
    assert v.verdict == "Stay" and v.reasons[0] == "No lower-rate offer passes the break-even check."
    assert "OF0211 is a teaser offer" in v.teaser_note and "the cheapest on total cost" in v.teaser_note and "fee of ₹15,000" in v.teaser_note
    assert "rests on the teaser's terms" in v.teaser_note and "Switching does not pass the checks today." in v.teaser_note


# ---------------------------------------------------------------- Wait
def test_a_lock_in_gives_wait_with_the_date_and_the_ai_cannot_record_anything_else(tmp_path, svc):
    session, client, *_ = monitor(tmp_path, svc, question("B0009", "LN00011"), [*evidence("LN00011"), verdict("LN00011", "Stay"), verdict("LN00011", "Wait"), say()])
    out = session.run("m4")
    assert "the engine's checks give Wait for LN00011, not Stay" in error_text(client, 3) and "2027-08-09" in error_text(client, 3)
    (v,) = out.verdicts
    assert v.verdict == "Wait" and v.lock_in_end == "2027-08-09" and "lock-in until 2027-08-09" in v.reasons[0]


# ---------------------------------------------------------------- the engine's verdict is enforced
def test_a_verdict_the_engine_does_not_give_is_refused_and_the_reasons_are_told(tmp_path, svc):
    session, client, *_ = monitor(tmp_path, svc, question("B0001", "LN00001"), [*evidence("LN00001"), verdict("LN00001", "Stay"), verdict("LN00001", "Switch"), say()])
    out = session.run("m5")
    assert "give Switch for LN00001, not Stay" in error_text(client, 3) and out.verdicts[0].verdict == "Switch"


def test_a_verdict_needs_the_evidence_first(tmp_path, svc):
    session, client, *_ = monitor(tmp_path, svc, question("B0001", "LN00001"), [verdict("LN00001", "Switch"), call("scan_better_offers", loan_id="LN00001"), verdict("LN00001", "Switch"), *[call("check_rules", loan_id="LN00001")],
                                                                               verdict("LN00001", "Switch"), say()])
    out = session.run("m6")
    assert "call scan_better_offers and check_rules for LN00001 first" in error_text(client, 1)
    assert "call check_rules for LN00001 first" in error_text(client, 3) and out.verdicts[0].verdict == "Switch"


def test_a_verdict_is_only_for_the_loan_in_the_request_and_only_once(tmp_path, svc):
    session, client, *_ = monitor(tmp_path, svc, question("B0001", "LN00001"), [*evidence("LN00001"), verdict("LN00099", "Stay"), verdict("LN00001", "Switch"), verdict("LN00001", "Switch"), say()])
    session.run("m7")
    assert "only for the loan in the request (LN00001)" in error_text(client, 3) and "already has a verdict" in error_text(client, 5)


def test_an_unknown_verdict_never_reaches_the_function(tmp_path, svc):
    session, client, *_ = monitor(tmp_path, svc, question("B0001", "LN00001"), [*evidence("LN00001"), verdict("LN00001", "Buy"), verdict("LN00001", "Switch"), say()])
    session.run("m8")
    assert "must be one of" in error_text(client, 3)


# ---------------------------------------------------------------- the fee only the person can give
MCLR = ("B0010", "LN00013")


def test_an_mclr_loan_must_be_checked_for_repricing_before_a_verdict(tmp_path, svc):
    session, client, *_ = monitor(tmp_path, svc, question(*MCLR), [*evidence(MCLR[1]), verdict(MCLR[1], "Stay"), say()])
    with pytest.raises(Exception):
        session.run("m9")
    assert "priced on the lender's MCLR: call check_same_lender_repricing first" in error_text(client, 3)


def test_a_missing_fee_stops_and_asks_but_still_gives_the_transfer_answer_marked_incomplete(tmp_path, svc):
    session, client, *_ = monitor(tmp_path, svc, question(*MCLR), [*evidence(MCLR[1]), call("check_same_lender_repricing", loan_id=MCLR[1]), verdict(MCLR[1], "Stay"), say("I need the fee")])
    out = session.run("m10")
    assert out.status == "needs_information" and "fee your lender charges" in out.needs[0][0] and "never assumed, not even zero" in out.needs[0][1]
    (v,) = out.verdicts
    assert v.verdict == "Stay" and v.incomplete and v.needs and "check_same_lender_repricing" not in [r["tool"] for r in out.tool_results]


def test_with_the_fee_given_the_repricing_is_checked_and_a_failing_one_is_said_so(tmp_path, svc):
    svc.give_conversion_fee(MCLR[1], D(5000))
    session, *_ = monitor(tmp_path, svc, question(*MCLR), [*evidence(MCLR[1]), call("check_same_lender_repricing", loan_id=MCLR[1]), verdict(MCLR[1], "Stay"), say()])
    out = session.run("m11")
    (v,) = out.verdicts
    assert out.status == "ready" and not v.incomplete and "does not pass either" in v.reasons[-1] and "saving never covers the switching cost" in v.reasons[-1]


def test_the_agent_cannot_supply_the_fee(tmp_path, svc):
    session, client, *_ = monitor(tmp_path, svc, question(*MCLR), [call("check_same_lender_repricing", loan_id=MCLR[1], conversion_fee=0), say()])
    with pytest.raises(Exception):
        session.run("m12")
    assert "unexpected fields" in error_text(client, 1)  # the tool takes no fee: only the person's own record counts


# ---------------------------------------------------------------- what changed
def test_a_rate_change_reports_what_changed_and_which_of_the_borrowers_loans_it_reaches(tmp_path, svc):
    req = MonitorRequest("rate_change", "B0001", since=date(2026, 11, 1))
    session, *_ = monitor(tmp_path, svc, req, [call("detect_benchmark_changes", since="2026-11-01"), call("get_next_reset", loan_id="LN00001"), say()])
    out = session.run("m13")
    assert out.what_changed == ("The repo rate changed from 5.50% to 6.00% on 2026-12-04; it reaches 379 open loans.",)
    assert out.affected_loans == ("LN00001",) and out.verdicts == ()
    assert out.resets == ("LN00001: the rate is 9.40% now; it resets next on 2027-03-10 to 9.40% (benchmarks held at today's value).",)


def test_a_rate_change_with_nothing_looked_up_hands_over(tmp_path, svc):
    session, _, log = monitor(tmp_path, svc, MonitorRequest("rate_change", "B0001", since=date(2026, 11, 1)), [say()])
    out = session.run_or_hand_over("m14", Store(tmp_path / "store"), log)
    assert out.status == "handed_over" and "did not look up what changed in the rates" in out.handover.reason


def test_the_ai_may_only_use_the_date_in_the_request(tmp_path, svc):
    req = MonitorRequest("rate_change", "B0001", since=date(2026, 11, 1))
    session, client, *_ = monitor(tmp_path, svc, req, [call("detect_benchmark_changes", since="2020-01-01"), call("detect_benchmark_changes", since="2026-11-01", until="2026-11-15"),
                                                       call("detect_benchmark_changes", since="2026-11-01"), say()])
    out = session.run("m15")
    assert "since 2026-11-01, the date in the request" in error_text(client, 1) and "leave `until` out" in error_text(client, 2) and out.what_changed


def test_a_bonus_reports_the_event_in_the_engines_words(tmp_path, svc):
    req = MonitorRequest("bonus", "B0004", since=date(2026, 11, 1))
    session, *_ = monitor(tmp_path, svc, req, [call("detect_life_events", borrower_id="B0004", since="2026-11-01"), say()])
    assert session.run("m16").what_changed == ("On 2026-11-28: a bonus of ₹300000.00.",)


def test_an_event_about_a_window_needs_its_date_and_a_question_needs_its_loan():
    with pytest.raises(ValueError):
        MonitorRequest("rate_change", "B0001")
    with pytest.raises(ValueError):
        MonitorRequest("borrower_question", "B0001")
    with pytest.raises(ValueError):
        MonitorRequest("letter_uploaded", "B0001")


# ---------------------------------------------------------------- the guards
def test_another_borrowers_loan_is_refused(tmp_path, svc):
    session, client, *_ = monitor(tmp_path, svc, question("B0001", "LN00001"), [call("scan_better_offers", loan_id="LN00002"), *evidence("LN00001"), verdict("LN00001", "Switch"), say()])
    out = session.run("m17")
    assert "not a loan of borrower B0001" in error_text(client, 1) and out.failed and out.verdicts


def test_the_loan_figures_for_the_offer_comparison_come_from_the_data_not_the_ai(tmp_path, svc):
    bad = dict(teaser_args(svc, "LN00006"), amount=1000000.0)
    session, client, *_ = monitor(tmp_path, svc, question("B0006", "LN00006"), [call("compare_loan_offers", **bad), call("compare_loan_offers", **dict(teaser_args(svc, "LN00006"), balance_transfer=False)),
                                                                               *evidence("LN00006"), call("compare_loan_offers", **teaser_args(svc, "LN00006")), verdict("LN00006", "Stay"), say()])
    session.run("m18")
    assert "the figures come from the data, not from you" in error_text(client, 1) and "as a balance transfer" in error_text(client, 2)


def test_the_alert_check_only_takes_the_saving_the_scan_returned(tmp_path, svc):
    session, client, *_ = monitor(tmp_path, svc, question("B0001", "LN00001"), [
        call("should_raise_refinance_alert", monthly_saving_now=99999), call("scan_better_offers", loan_id="LN00001"), call("should_raise_refinance_alert", monthly_saving_now=3475),
        call("should_raise_refinance_alert", monthly_saving_now=3475, saving_when_declined=1000), call("check_rules", loan_id="LN00001"), verdict("LN00001", "Switch"), say()])
    out = session.run("m19")
    assert "first-month saving the offer scan returned" in error_text(client, 1) and "has not declined an alert before" in error_text(client, 4)
    assert out.alert is True


def test_the_persons_declined_saving_can_be_used_when_it_is_theirs(tmp_path, svc):
    req = MonitorRequest("borrower_question", "B0001", "LN00001", saving_when_declined=D(3000))
    session, *_ = monitor(tmp_path, svc, req, [*evidence("LN00001"), call("should_raise_refinance_alert", monthly_saving_now=3475, saving_when_declined=3000), verdict("LN00001", "Switch"), say()])
    assert session.run("m20").alert is False  # 3475 is not more than 20% above 3000 (3600)


# ---------------------------------------------------------------- stops
def test_no_verdict_for_the_loan_in_question_hands_over_with_a_checkpoint(tmp_path, svc):
    session, _, log = monitor(tmp_path, svc, question("B0001", "LN00001"), [*evidence("LN00001"), say()])
    out = session.run_or_hand_over("m21", Store(tmp_path / "store"), log)
    assert out.status == "handed_over" and "did not give a verdict for LN00001" in out.handover.reason and out.handover.checkpoint_id


def test_an_engine_hand_over_is_passed_on_as_a_hand_over(tmp_path, svc, monkeypatch):
    original = svc.position
    monkeypatch.setattr(svc, "position", lambda l: original(l).with_(emi=D(1)) if l == "LN00003" else original(l))  # a fixed loan whose EMI cannot cover the interest
    monkeypatch.setattr(svc, "better_offers", lambda loan_id, top=3: (_ for _ in ()).throw(__import__("loanpilot.engine", fromlist=["MustHandOver"]).MustHandOver("the EMI does not cover the interest (negative amortisation): hand over")))
    session, _, log = monitor(tmp_path, svc, question("B0003", "LN00003"), [call("scan_better_offers", loan_id="LN00003"), say()])
    out = session.run_or_hand_over("m22", Store(tmp_path / "store"), log)
    assert out.status == "handed_over" and "negative amortisation" in out.handover.reason


def test_the_cost_cap_hands_over(tmp_path, svc):
    session, _, log = monitor(tmp_path, svc, question("B0001", "LN00001"), [*evidence("LN00001"), say()], cap=D("0.00001"))
    out = session.run_or_hand_over("m23", Store(tmp_path / "store"), log)
    assert out.status == "handed_over" and "cost cap" in out.handover.reason


def test_a_session_runs_once(tmp_path, svc):
    session, *_ = monitor(tmp_path, svc, question("B0001", "LN00001"), [*evidence("LN00001"), verdict("LN00001", "Switch"), say()])
    session.run("m24")
    with pytest.raises(ValueError, match="runs once"):
        session.run("m24b")


# ---------------------------------------------------------------- words and personal data
def test_the_ais_words_are_not_part_of_the_outcome(tmp_path, svc):
    session, *_ = monitor(tmp_path, svc, question("B0001", "LN00001"), [*evidence("LN00001"), verdict("LN00001", "Switch"), say("Switch now and save ₹99,999, guaranteed!")])
    out = session.run("m25")
    assert "99,999" not in repr(out) and "guaranteed" not in repr(out) and not hasattr(out, "note")


def test_a_name_never_reaches_the_model_or_the_hand_over(tmp_path, svc):
    known = KnownPersonalData(names=("Ravi Kumar",))
    req = MonitorRequest("borrower_question", "B0001", "LN00001", question="I am Ravi Kumar, should I switch?")
    session, client, log = monitor(tmp_path, svc, req, [say()], known=known)
    out = session.run_or_hand_over("m26", Store(tmp_path / "store"), log)  # no verdict: a hand-over, and `known` is not passed again
    assert out.status == "handed_over" and "Ravi" not in client.everything_sent and "Ravi" not in out.handover.asked
    assert "Ravi" not in json.dumps(Store(tmp_path / "store").last_checkpoint("m26"))


# ---------------------------------------------------------------- the independent review's findings (18 Dec)
def test_a_result_the_output_gate_refuses_is_never_used_as_evidence(tmp_path, svc):
    svc.give_conversion_fee(MCLR[1], D(10) ** 16)  # an impossible fee: the repricing result is refused by the output gate
    session, client, *_ = monitor(tmp_path, svc, question(*MCLR), [*evidence(MCLR[1]), call("check_same_lender_repricing", loan_id=MCLR[1]), verdict(MCLR[1], "Stay"), say()])
    with pytest.raises(Exception):
        session.run("r1")
    assert "impossible result" in error_text(client, 3) and "call check_same_lender_repricing first" in error_text(client, 4)  # the refused result is not evidence


def test_the_persons_declined_saving_cannot_be_dropped_or_added_by_the_ai(tmp_path, svc):
    req = MonitorRequest("borrower_question", "B0001", "LN00001", saving_when_declined=D(3400))
    session, client, *_ = monitor(tmp_path, svc, req, [*evidence("LN00001"), call("should_raise_refinance_alert", monthly_saving_now=3475),
                                                       call("should_raise_refinance_alert", monthly_saving_now=3475, saving_when_declined=1000),
                                                       call("should_raise_refinance_alert", monthly_saving_now=3475, saving_when_declined=3400), verdict("LN00001", "Switch"), say()])
    out = session.run("r2")
    assert "give exactly that as saving_when_declined" in error_text(client, 3) and "give exactly that" in error_text(client, 4)
    assert out.alert is False  # 3475 is only 2.2% above 3400: not more than 20%
    plain, c2, *_ = monitor(tmp_path, svc, question("B0001", "LN00001"), [*evidence("LN00001"), call("should_raise_refinance_alert", monthly_saving_now=3475, saving_when_declined=3400), say()])
    with pytest.raises(Exception):
        plain.run("r2b")
    assert "has not declined an alert before" in error_text(c2, 3)


def test_the_end_of_the_window_is_the_one_in_the_request(tmp_path, svc):
    req = MonitorRequest("rate_change", "B0001", since=date(2026, 1, 1), until=date(2026, 2, 1))
    session, client, *_ = monitor(tmp_path, svc, req, [call("detect_benchmark_changes", since="2026-01-01"), call("detect_benchmark_changes", since="2026-01-01", until="2026-12-01"),
                                                       call("detect_benchmark_changes", since="2026-01-01", until="2026-02-01"), say()])
    out = session.run("r3")
    assert "use until 2026-02-01, the date in the request" in error_text(client, 1) and "use until 2026-02-01" in error_text(client, 2)
    assert out.what_changed == ("No benchmark changed between 2026-01-01 and 2026-02-01.",)  # not the changes of October and December


def test_life_events_after_the_end_of_the_window_are_not_reported(tmp_path, svc):
    req = MonitorRequest("bonus", "B0004", since=date(2020, 1, 1), until=date(2020, 6, 1))
    session, *_ = monitor(tmp_path, svc, req, [call("detect_life_events", borrower_id="B0004", since="2020-01-01"), say()])
    assert session.run("r4").what_changed == ("No income change, bonus or prepayment was recorded in that window.",)


def test_the_ai_may_not_choose_how_many_changes_are_listed(tmp_path, svc):
    req = MonitorRequest("rate_change", "B0001", since=date(2026, 11, 1))
    session, client, *_ = monitor(tmp_path, svc, req, [call("detect_benchmark_changes", since="2026-11-01", limit=1), call("detect_benchmark_changes", since="2026-11-01"), say()])
    session.run("r5")
    assert "leave `limit` out" in error_text(client, 1)


def test_the_same_lender_check_is_only_for_the_loan_in_the_request_and_only_if_it_is_mclr_priced(tmp_path, svc):
    session, client, *_ = monitor(tmp_path, svc, question("B0002", "LN00002"), [call("check_same_lender_repricing", loan_id="LN00002"), *evidence("LN00002"), verdict("LN00002", "Stay"), say()])
    out = session.run("r6")
    assert "is not priced on the lender's MCLR" in error_text(client, 1) and out.status == "ready" and out.needs == ()  # no fee was asked for a loan that has none to reprice
    other, c2, *_ = monitor(tmp_path, svc, question(*MCLR), [call("check_same_lender_repricing", loan_id="LN00014"), *evidence(MCLR[1]), call("check_same_lender_repricing", loan_id=MCLR[1]), verdict(MCLR[1], "Stay"), say()])
    other.run("r6b")
    assert "for the loan in the request (LN00013)" in error_text(c2, 1)  # B0010's other MCLR loan


# ---------------------------------------------------------------- found live on Expo day: B0005's check ran out of steps guessing the months left
def test_the_ai_is_told_the_exact_months_the_offer_comparison_accepts_before_it_starts(tmp_path, svc):
    """LN00005 shows 162 months in the records and 171 as rates stand, but the comparison takes the contract's 119: an AI cannot guess that."""
    session, client, _ = monitor(tmp_path, svc, question("B0005", "LN00005"), [*evidence("LN00005"), call("compare_loan_offers", **teaser_args(svc, "LN00005")), verdict("LN00005", "Stay"), say()])
    out = session.run("m1")
    told = json.dumps(client.calls[0]["messages"], default=str)
    assert "amount 3023269.56, months 119, loan_type home, credit_score 750, balance_transfer true" in told
    assert out.verdicts[0].verdict == "Stay"


@pytest.mark.parametrize("months", [162, 171])
def test_a_refused_comparison_says_exactly_what_to_send(tmp_path, svc, months):
    wrong = dict(teaser_args(svc, "LN00005"), months=months)
    session, client, _ = monitor(tmp_path, svc, question("B0005", "LN00005"), [call("compare_loan_offers", **wrong), *evidence("LN00005"), verdict("LN00005", "Stay"),
                                                                               call("compare_loan_offers", **teaser_args(svc, "LN00005")), verdict("LN00005", "Stay"), say()])
    session.run("m1")
    assert "months 119" in error_text(client, 1) and "months 119" in error_text(client, 4)
