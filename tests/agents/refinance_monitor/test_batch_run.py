"""Plan item 7.9, the batch run: every open loan through the whole app on the demo model, no crash, no unexplained alert, runtime recorded.

The full run over all 1,483 open loans is `python -m loanpilot.agents.refinance_monitor.batch_run` (a few minutes); this runs the demo loans,
a loan in its lock-in and an MCLR loan, and proves that the check would catch each kind of problem.
"""

from types import SimpleNamespace

from loanpilot.agents.refinance_monitor.batch_run import check_case, run


def test_the_demo_loans_a_lock_in_and_an_mclr_loan_run_clean_through_the_whole_app():
    r = run(["LN00001", "LN00002", "LN00006", "LN00011", "LN00013"])
    assert r["problems"] == [] and r["loans"] == 5 and r["borrowers"] == 1000
    assert r["states"] == {"waiting_for_approval": 4, "handed_over": 1}
    assert r["verdicts"] == {"Switch": 1, "Stay": 2, "Wait": 1}  # DC01 Switch, DC02 and DC06 Stay, LN00011 in its lock-in
    assert r["handed_for"] == {"the fee your lender charges to move this loan to repo-linked pricing": 1}  # the MCLR loan asks, never assumes (ADR 0001)
    assert set(r["per_case_ms"]) == {"median", "p95", "max"} and r["seconds"] >= 0  # the runtime is recorded


def _waiting(verdict, **offer):
    case = SimpleNamespace(case_id="CASE-1", loan_id="LN1", state="waiting_for_approval",
                           proposal=SimpleNamespace(numbers_verified=True, explanation="text"))
    best = {"offer_id": "OF1", "break_even": {"break_even_month": 15}, "margin": {"passed": True}, **offer}
    extra = {"monitor": {"alert": None, "verdicts": [{"loan_id": "LN1", "verdict": verdict, "reasons": ["why"], "estimate": "An estimate.", "best_offer": best}]}}
    return case, extra


def test_a_complete_switch_and_a_stay_pass():
    assert check_case(*_waiting("Switch")) == [] and check_case(*_waiting("Stay")) == []


def test_a_switch_without_the_engines_evidence_is_an_unexplained_switch():
    for broken in ({"margin": {"passed": False}}, {"break_even": {}}, {"offer_id": None}):
        assert any("unexplained Switch" in p for p in check_case(*_waiting("Switch", **broken))), broken


def test_a_verdict_without_reasons_or_estimate_an_unverified_proposal_or_an_alert_without_a_switch_is_caught():
    case, extra = _waiting("Stay")
    extra["monitor"]["verdicts"][0]["reasons"] = []
    assert check_case(case, extra)
    case, extra = _waiting("Stay")
    case.proposal.numbers_verified = False
    assert check_case(case, extra)
    case, extra = _waiting("Stay")
    extra["monitor"]["alert"] = True
    assert any("alert" in p for p in check_case(case, extra))
    case, extra = _waiting("Stay")
    extra["monitor"]["verdicts"] = []
    assert check_case(case, extra)


def test_hand_overs_must_say_why_and_what_is_needed_and_never_be_unexpected():
    case = SimpleNamespace(case_id="CASE-1", loan_id="LN1", state="handed_over", proposal=None)
    assert check_case(case, {"handover": {"reason": "the fee is needed", "needed": "the fee"}}) == []
    assert check_case(case, {"handover": {"reason": "the fee is needed", "needed": ""}})
    assert check_case(case, {"handover": {"reason": "an unexpected problem stopped the analysis: KeyError: x", "needed": "a person must look"}})
    assert check_case(SimpleNamespace(case_id="CASE-1", loan_id="LN1", state="analysing", proposal=None), {})
