"""Group F: refinancing and balance transfer (skills 32, 33, 34).

Whether a foreclosure charge on the old loan is allowed is decided by the rule check (skill 37);
the caller passes the allowed % in. GST at 18% is added to the processing fee and the foreclosure
charge (R8, D-026); other charges are taken as given.
"""

from dataclasses import dataclass
from decimal import Decimal

from ..missing import MissingInformation
from ..money import ZERO, to_paise
from ..rules import gst_on
from ..rates import RateSource
from .position import Position, run_off
from .schedule import constant_rate_schedule

BREAK_EVEN_MAX_SHARE = Decimal("0.5")  # proposed (D-023): within the first half of the months left
BREAK_EVEN_MAX_MONTHS = 36  # proposed (D-023)
REALERT_GROWTH_PCT = Decimal("20")  # proposed (D-023)


@dataclass(frozen=True)
class SwitchingCost:
    processing_fee: Decimal
    other_charges: Decimal
    foreclosure_charge: Decimal
    gst: Decimal  # on the processing fee and the foreclosure charge
    gst_included: bool = True

    @property
    def total(self) -> Decimal:
        return self.processing_fee + self.other_charges + self.foreclosure_charge + self.gst


def switching_cost(balance: Decimal, processing_fee: Decimal, other_charges: Decimal, foreclosure_pct_allowed: Decimal) -> SwitchingCost:
    """Skill 32. `foreclosure_pct_allowed` must come from the rule check: 0 when the rules forbid the charge."""
    if foreclosure_pct_allowed < ZERO or processing_fee < ZERO or other_charges < ZERO or balance < ZERO:
        raise ValueError("amounts and charges cannot be negative")
    foreclosure = to_paise(balance * foreclosure_pct_allowed / Decimal(100))
    return SwitchingCost(processing_fee, other_charges, foreclosure, gst_on(processing_fee) + gst_on(foreclosure))


@dataclass(frozen=True)
class BreakEven:
    months_left: int
    old_emi: Decimal
    new_emi: Decimal
    first_month_saving: Decimal
    switching_cost: Decimal
    break_even_month: int | None  # None = never
    total_saving: Decimal  # all monthly savings, before the switching cost
    assumption: str = "Floating rates stay at today's benchmark for the rest of both loans."

    @property
    def net_saving(self) -> Decimal:
        return self.total_saving - self.switching_cost


def break_even(pos: Position, rates: RateSource, new_rate_pct: Decimal, switching_cost_total: Decimal) -> BreakEven:
    """Skill 33. New loan for the same balance and the same months left; old loan run on `rates`."""
    old = run_off(pos, rates)
    new = constant_rate_schedule(pos.balance, new_rate_pct, old.months, pos.next_due)
    cumulative = ZERO
    month = None
    for m in range(old.months):
        cumulative += old.payments[m] - new.rows[m].payment
        if month is None and cumulative >= switching_cost_total:
            month = m + 1
    return BreakEven(
        old.months, pos.emi, new.emi, old.payments[0] - new.rows[0].payment, switching_cost_total,
        month if cumulative > ZERO else None, cumulative,
    )


@dataclass(frozen=True)
class Margin:
    passed: bool
    break_even_month: int | None
    margin_months: int | None
    reason: str


def break_even_margin(be: BreakEven) -> Margin:
    """Skill 34. Proposed rule (D-023): break-even within the first half of the months left, and within 36 months."""
    if be.break_even_month is None:
        return Margin(False, None, None, "the saving never covers the switching cost")
    margin = be.months_left - be.break_even_month
    limit = min(int(be.months_left * BREAK_EVEN_MAX_SHARE), BREAK_EVEN_MAX_MONTHS)
    if be.break_even_month > limit:
        return Margin(False, be.break_even_month, margin, f"break-even in month {be.break_even_month}, after the limit of month {limit}")
    return Margin(True, be.break_even_month, margin, f"break-even in month {be.break_even_month}, {margin} months before the loan ends")


def should_alert(monthly_saving_now: Decimal, saving_when_declined: Decimal | None) -> bool:
    """Skill 19, code side. Repeat a declined alert only if the saving has grown by more than 20% (proposed, D-023)."""
    if saving_when_declined is None:
        return True
    if saving_when_declined <= ZERO:
        return monthly_saving_now > ZERO
    return monthly_saving_now > saving_when_declined * (1 + REALERT_GROWTH_PCT / Decimal(100))


NEGOTIATE_SHARE_PCT = Decimal(90)  # proposed (D-023, grilling M3): asking the current lender wins if it saves at least this share of a transfer's saving


def saving_after_cost(total_saving: Decimal, switching_cost: Decimal) -> Decimal:
    """What a switch (or a repricing) really saves: the saving over the rest of the loan, less what it costs. This is how the engine ranks transfers (`BreakEven.net_saving`)."""
    return total_saving - switching_cost


def prefer_same_lender(repricing_net_saving: Decimal, transfer_net_saving: Decimal | None) -> bool:
    """Skill 36, step 2: does asking the current lender to reprice save "nearly as much" as the best transfer?

    Both are savings AFTER their own switching cost (`saving_after_cost`), and both options must already have passed the margin check.
    With no passing transfer, any passing repricing wins.
    """
    if transfer_net_saving is None:
        return True
    return repricing_net_saving >= transfer_net_saving * NEGOTIATE_SHARE_PCT / Decimal(100)


# ---------------------------------------------------------------- 35 check-same-lender-repricing
@dataclass(frozen=True)
class Repricing:
    eligible: bool  # R6: a borrower who can prepay without charges may switch to the external benchmark
    lender_id: str
    new_spread_pct: Decimal  # the lender's repo-linked spread for this loan type, premium included
    new_rate_pct: Decimal
    conversion_fee: Decimal  # before GST
    break_even: BreakEven
    margin: "Margin"


def same_lender_repricing(
    pos: Position,
    rates: RateSource,
    rate_table: list[dict[str, str]],
    premium_pct: Decimal,
    conversion_fee: Decimal | None = None,
) -> Repricing:
    """Skill 35. Move an MCLR loan to the same lender's repo-linked rate (R6 allows existing MCLR
    borrowers who can prepay without charges to switch). The conversion fee is not in dataset v1:
    the person must give it: when it is not given, this stops and asks (ADR 0001, never assume a value)."""
    if pos.terms.benchmark_type != "mclr":
        raise ValueError("only MCLR-linked loans can be repriced to the repo rate this way")
    as_of_month = pos.as_of.strftime("%Y-%m")
    row = next((r for r in rate_table if r["month"] == as_of_month and r["lender_id"] == pos.terms.lender_id
                and r["loan_type"] == pos.loan_type and r["rate_type"] == "floating" and r["benchmark_type"] == "repo"), None)
    if row is None:
        raise ValueError(f"{pos.terms.lender_id} has no repo-linked rate for {pos.loan_type} loans in {as_of_month}")
    spread = Decimal(row["spread_pct"]) + premium_pct
    repo = rates.benchmark_on("repo", pos.terms.lender_id, pos.as_of)  # the repo rate on the position's date
    new_rate = repo + spread
    if conversion_fee is None:
        raise MissingInformation("the fee your lender charges to move this loan to repo-linked pricing",
                                 "It is not in the data, so I cannot work out whether repricing pays without it.")
    fee = conversion_fee
    be = break_even(pos, rates, new_rate, fee + gst_on(fee))
    # R6: only a borrower who can prepay without charges, and is not held by a lock-in, may switch.
    eligible = pos.foreclosure_charge_pct == ZERO and pos.part_prepayment_charge_pct == ZERO and not pos.in_lock_in
    return Repricing(eligible, pos.terms.lender_id, spread, new_rate, fee, be, break_even_margin(be))
