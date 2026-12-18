"""The Refinance Monitor's verdict: Switch, Stay, Negotiate or Wait, derived by code from the engine's own results (grilling M2).

The AI never chooses a verdict; it fetches the evidence with its tools and asks to record the verdict the engine's checks give. Nothing here
calculates: it reads the engine's margin check, the lock-in end date the rules give, and the engine's own comparison of the two savings.
Every sentence is the engine's text or a fixed sentence below, so no AI words reach the person (M7).
"""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from ...engine.refinance import prefer_same_lender, saving_after_cost
from ...money import inr

SWITCH, STAY, NEGOTIATE, WAIT = "Switch", "Stay", "Negotiate", "Wait"
VERDICTS = (SWITCH, STAY, NEGOTIATE, WAIT)

ESTIMATE_NOTE = ("This is an estimate, not an offer. The figures assume floating rates stay at today's benchmark. "
                 "Confirm every number with the bank before you act. You decide.")
ASK_TO_MATCH = "Ask your current lender to match this offer before you switch."
FEE_NEEDED = ("the fee your lender charges to move this loan to repo-linked pricing",
              "I cannot check whether asking your current lender is cheaper than switching without it. Please ask the person; it is never assumed, not even zero.")


@dataclass(frozen=True)
class Evidence:
    """What the Monitor's tools returned for one loan (the engine's results, unchanged)."""

    scan: dict  # scan_better_offers: {"scan": {...}}
    rules: dict  # check_rules
    as_of: date
    repricing: dict | None = None  # check_same_lender_repricing, once the person has given the fee
    fee_missing: bool = False  # an MCLR loan whose conversion fee the person has not given
    comparison: list | None = None  # compare_loan_offers' ranked offers (cheapest total cost first), when it was needed


@dataclass(frozen=True)
class Verdict:
    loan_id: str
    verdict: str
    reasons: tuple[str, ...]
    best_offer: dict | None = None  # the best transfer that passes the checks, with its engine figures
    teaser_note: str = ""
    incomplete: bool = False  # the person has not yet given something the answer needs
    needs: tuple[tuple[str, str], ...] = ()
    lock_in_end: str | None = None
    estimate: str = ESTIMATE_NOTE
    notes: tuple[str, ...] = field(default=())


def _sentence(text: str) -> str:
    text = text.strip()
    return (text[0].upper() + text[1:]).rstrip(".") + "."


def _teaser_note(ev: Evidence, verdict: str, best_id: str | None) -> str:
    if not ev.comparison or not ev.comparison[0].get("is_teaser"):
        return ""
    t = ev.comparison[0]
    nxt = ev.comparison[1] if len(ev.comparison) > 1 else None
    note = (f"{t['offer_id']} is a teaser offer at {t['rate_pct']}%: the cheapest on total cost over the whole loan ({inr(t['total_cost'])}"
            + (f" against {inr(nxt['total_cost'])} for {nxt['offer_id']}" if nxt else "")
            + f"), with a fee of {inr(t['processing_fee'])} and other charges of {inr(t['other_charges'])}. Its discount rests on the teaser's terms.")
    if verdict == SWITCH and best_id != t["offer_id"]:
        note += f" This teaser does not pass the checks; the switch is to {best_id}."
    elif verdict != SWITCH:
        note += " Switching does not pass the checks today."
    return note


def derive(loan_id: str, ev: Evidence) -> Verdict:
    """The verdict the engine's checks give for this loan."""
    scan = ev.scan["scan"]
    lock_in = ev.rules["allowed"].get("lock_in_end")
    best = scan["candidates"][0] if scan["candidates"] else None
    needs = (FEE_NEEDED,) if ev.fee_missing else ()
    best_offer = None if best is None else {
        "offer_id": best["offer_id"], "rate_pct": best["new_rate_pct"], "is_teaser": best["is_teaser"], "cost": best["cost"],
        "break_even": best["break_even"], "margin": best["margin"]}

    if lock_in and date.fromisoformat(lock_in) > ev.as_of:  # Wait only for a lock-in (grilling M5)
        return Verdict(loan_id, WAIT, (_sentence(f"the loan is in its lock-in until {lock_in}; switching is not allowed yet"),), None,
                       _teaser_note(ev, WAIT, None), bool(needs), needs, lock_in)

    rp = ev.repricing["repricing"] if ev.repricing else None
    rp_passes = bool(rp and rp["eligible"] and rp["margin"]["passed"])
    rp_net = saving_after_cost(Decimal(rp["break_even"]["total_saving"]), Decimal(rp["break_even"]["switching_cost"])) if rp_passes else None
    best_net = saving_after_cost(Decimal(best["break_even"]["total_saving"]), Decimal(best["break_even"]["switching_cost"])) if best else None
    if rp_passes and prefer_same_lender(rp_net, best_net):
        reasons = [_sentence("asking your current lender to move this loan to its repo-linked rate passes the break-even check: " + rp["margin"]["reason"]),
                   _sentence(f"after its own cost it saves {inr(rp_net)}" + (f" against {inr(best_net)} for the best transfer after its cost" if best else "") + ", and has no transfer fees")]
        return Verdict(loan_id, NEGOTIATE, tuple(reasons), best_offer, _teaser_note(ev, NEGOTIATE, best["offer_id"] if best else None), False, (), None)

    if best:
        reasons = [_sentence(best["margin"]["reason"]), ASK_TO_MATCH]
        if best["is_teaser"]:
            reasons.append(_sentence(f"{best['offer_id']} is a teaser offer: its discount rests on the teaser's terms"))
        return Verdict(loan_id, SWITCH, tuple(reasons), best_offer, _teaser_note(ev, SWITCH, best["offer_id"]), bool(needs), needs, None)

    reasons = [_sentence(scan["reason"] or "no offer passes the checks")]
    if rp is not None and not rp_passes:
        reasons.append(_sentence("asking your current lender to reprice does not pass either: " + rp["margin"]["reason"]) if rp["eligible"]
                       else _sentence("this loan cannot move to the lender's repo-linked rate (rule R6: only a loan that can be prepaid without charges can)"))
    return Verdict(loan_id, STAY, tuple(reasons), None, _teaser_note(ev, STAY, None), bool(needs), needs, None)
