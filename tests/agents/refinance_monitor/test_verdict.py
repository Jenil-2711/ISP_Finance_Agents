"""The Monitor's verdict is pure code: given the engine's results, the verdict. Negotiate cannot be produced from dataset v1
(no MCLR loan's repricing passes the margin check, even with a fee of zero), so it is tested here on made-up engine results."""

from datetime import date
from decimal import Decimal as D

import pytest

from loanpilot.agents.refinance_monitor.verdict import ASK_TO_MATCH, ESTIMATE_NOTE, FEE_NEEDED, NEGOTIATE, STAY, SWITCH, WAIT, Evidence, derive
from loanpilot.engine.refinance import NEGOTIATE_SHARE_PCT, prefer_same_lender, saving_after_cost

AS_OF = date(2026, 12, 11)


def candidate(offer="OF1", saving="100000", teaser=False, month=12, cost="0"):
    """`saving` is the saving over the rest of the loan BEFORE the switching cost `cost` (the engine's total_saving and switching_cost)."""
    return {"offer_id": offer, "new_rate_pct": "8.5", "is_teaser": teaser, "cost": {"processing_fee": "1"},
            "break_even": {"total_saving": saving, "switching_cost": cost, "break_even_month": month, "first_month_saving": "1000"},
            "margin": {"passed": True, "break_even_month": month, "margin_months": 100, "reason": f"break-even in month {month}, 100 months before the loan ends"}}


def scan(*cands, reason=None, checked=5):
    return {"scan": {"candidates": list(cands), "checked": checked, "reason": reason, "months_left": 200, "current_rate_pct": "9"}}


def rules(lock_in=None):
    return {"allowed": {"lock_in_end": lock_in}}


def repricing(saving="95000", passes=True, eligible=True, cost="0"):
    return {"repricing": {"eligible": eligible, "break_even": {"total_saving": saving, "switching_cost": cost},
                          "margin": {"passed": passes, "reason": "break-even in month 3, 150 months before the loan ends" if passes else "the saving never covers the switching cost"}}}


def ev(scan_, lock_in=None, rp=None, fee_missing=False, comparison=None):
    return Evidence(scan_, rules(lock_in), AS_OF, rp, fee_missing, comparison)


def test_the_engines_ninety_percent_rule_is_in_the_engine_and_inclusive():
    assert NEGOTIATE_SHARE_PCT == 90
    assert prefer_same_lender(D("90000"), D("100000")) and not prefer_same_lender(D("89999.99"), D("100000"))
    assert prefer_same_lender(D("1"), None)  # no passing transfer: any passing repricing wins


def test_a_saving_is_judged_after_its_own_cost():
    assert saving_after_cost(D("100000"), D("30000")) == D("70000")


@pytest.mark.parametrize("saving, verdict", [("90000", NEGOTIATE), ("100000", NEGOTIATE), ("89999.99", SWITCH)])
def test_negotiate_only_when_asking_the_lender_saves_nearly_as_much_after_cost(saving, verdict):
    v = derive("LN1", ev(scan(candidate(saving="130000", cost="30000")), rp=repricing(saving)))  # the transfer nets 100000; the repricing has no cost
    assert v.verdict == verdict
    if verdict == NEGOTIATE:
        assert "passes the break-even check" in v.reasons[0] and v.best_offer["offer_id"] == "OF1" and not v.incomplete


def test_a_transfer_that_looks_bigger_before_its_cost_does_not_beat_a_repricing_that_nets_more():
    """The review's case: the transfer saves 100000 but costs 30000 (nets 70000); the repricing saves 85000 and costs 1180 (nets 83820)."""
    v = derive("LN1", ev(scan(candidate(saving="100000", cost="30000")), rp=repricing("85000", cost="1180")))
    assert v.verdict == NEGOTIATE and "After its own cost it saves ₹83,820" in v.reasons[1] and "₹70,000 for the best transfer after its cost" in v.reasons[1]


def test_negotiate_when_no_transfer_passes_but_asking_the_lender_does():
    v = derive("LN1", ev(scan(reason="no lower-rate offer passes the break-even check"), rp=repricing("50000")))
    assert v.verdict == NEGOTIATE and v.best_offer is None


def test_a_repricing_that_fails_the_margin_never_gives_negotiate():
    assert derive("LN1", ev(scan(candidate()), rp=repricing(passes=False))).verdict == SWITCH
    v = derive("LN1", ev(scan(reason="no lower-rate offer passes the break-even check"), rp=repricing(passes=False)))
    assert v.verdict == STAY and "does not pass either" in v.reasons[1]


def test_a_loan_that_cannot_move_to_the_repo_linked_rate_says_why():
    v = derive("LN1", ev(scan(reason="no offer passes"), rp=repricing(eligible=False, passes=False)))
    assert v.verdict == STAY and "rule R6" in v.reasons[1]


def test_a_lock_in_gives_wait_even_when_a_switch_would_pass_and_names_the_date():
    v = derive("LN1", ev(scan(candidate()), lock_in="2027-08-09", rp=repricing()))
    assert v.verdict == WAIT and "lock-in until 2027-08-09" in v.reasons[0] and v.lock_in_end == "2027-08-09"


def test_a_lock_in_that_has_ended_does_not_block():
    assert derive("LN1", ev(scan(candidate()), lock_in="2026-12-11")).verdict == SWITCH  # ended today: not in the future


def test_switch_says_ask_the_lender_first_flags_a_teaser_and_carries_the_estimate_note():
    v = derive("LN1", ev(scan(candidate("OF9", teaser=True))))
    assert v.verdict == SWITCH and ASK_TO_MATCH in v.reasons and any("teaser" in r for r in v.reasons) and v.estimate == ESTIMATE_NOTE and "not an offer" in ESTIMATE_NOTE


def test_stay_is_the_default_and_uses_the_engines_own_reason():
    v = derive("LN1", ev(scan(reason="only 11 months left; refinancing rarely pays this late", checked=0)))
    assert v.verdict == STAY and v.reasons == ("Only 11 months left; refinancing rarely pays this late.",)


def test_a_missing_fee_marks_the_answer_incomplete_and_asks_but_still_gives_the_transfer_answer():
    v = derive("LN1", ev(scan(candidate()), fee_missing=True))
    assert v.verdict == SWITCH and v.incomplete and v.needs == (FEE_NEEDED,)
    assert not derive("LN1", ev(scan(candidate()))).incomplete


def test_the_teaser_note_names_the_offer_its_fee_and_says_switching_does_not_pass():
    ranked = [{"offer_id": "OF0211", "rate_pct": "8.45", "total_cost": "100", "processing_fee": "15000.00", "other_charges": "32000.00", "is_teaser": True},
              {"offer_id": "OF0120", "rate_pct": "8.60", "total_cost": "200", "processing_fee": "1", "other_charges": "1", "is_teaser": False}]
    v = derive("LN1", ev(scan(reason="no lower-rate offer passes the break-even check"), comparison=ranked))
    assert v.verdict == STAY and "OF0211 is a teaser offer at 8.45%" in v.teaser_note and "fee of ₹15,000" in v.teaser_note
    assert "rests on the teaser's terms" in v.teaser_note and "Switching does not pass the checks today." in v.teaser_note
    assert derive("LN1", ev(scan(candidate()), comparison=[{**ranked[0], "is_teaser": False}, ranked[1]])).teaser_note == ""


def test_a_switch_to_a_different_offer_does_not_say_that_switching_fails():
    """The review's case: the cheapest-on-total-cost teaser does not pass, but another offer does: the verdict is Switch, and the note must not contradict it."""
    ranked = [{"offer_id": "OF0211", "rate_pct": "8.45", "total_cost": "100", "processing_fee": "15000.00", "other_charges": "32000.00", "is_teaser": True},
              {"offer_id": "OF0120", "rate_pct": "8.60", "total_cost": "200", "processing_fee": "1", "other_charges": "1", "is_teaser": False}]
    v = derive("LN1", ev(scan(candidate("OF0120")), comparison=ranked))
    assert v.verdict == SWITCH and "This teaser does not pass the checks; the switch is to OF0120." in v.teaser_note and "Switching does not pass the checks today" not in v.teaser_note
