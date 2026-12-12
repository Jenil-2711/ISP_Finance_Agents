"""Skill 10, calculate-total-cost: what a loan really costs, fees included.

Fees in dataset v1 exclude GST. GST at 18% is added to the processing fee (rule R8, decision
D-026). Other one-time charges (legal, valuation, stamp duty) are taken as given.
"""

from dataclasses import dataclass
from decimal import Decimal

from ..money import ZERO, to_paise
from ..rules import gst_on
from .schedule import Schedule


def processing_fee(amount: Decimal, fee_pct: Decimal, fee_min: Decimal | None, fee_max: Decimal | None) -> Decimal:
    """amount x fee %, raised to the minimum or cut to the maximum (an empty maximum means no cap)."""
    if amount < ZERO or fee_pct < ZERO:
        raise ValueError("amount and fee must not be negative")
    if amount == ZERO:
        return ZERO  # no loan, no fee: the minimum applies only to a real loan
    fee = to_paise(amount * fee_pct / Decimal(100))
    if fee_min is not None and fee < fee_min:
        fee = fee_min
    if fee_max is not None and fee > fee_max:
        fee = fee_max
    return fee


@dataclass(frozen=True)
class TotalCost:
    principal: Decimal  # amount borrowed (before moratorium interest)
    total_paid: Decimal  # every EMI and prepayment
    total_interest: Decimal  # total_paid - principal (includes moratorium interest)
    processing_fee: Decimal  # before GST
    gst: Decimal  # GST on the processing fee
    other_charges: Decimal
    total_cost: Decimal  # total_paid + fee + GST + other charges
    gst_included: bool = True


def total_cost(
    principal: Decimal,
    sched: Schedule,
    processing_fee_inr: Decimal = ZERO,
    other_charges_inr: Decimal = ZERO,
) -> TotalCost:
    """Total cost of a schedule that runs to the end of the loan."""
    if principal < ZERO or processing_fee_inr < ZERO or other_charges_inr < ZERO:
        raise ValueError("amounts cannot be negative")
    if sched.outstanding_principal != ZERO:
        raise ValueError("the schedule does not run to the end of the loan")
    paid = sched.total_payments + sched.total_prepayments
    return TotalCost(
        principal=principal,
        total_paid=paid,
        total_interest=paid - principal,
        processing_fee=processing_fee_inr,
        gst=gst_on(processing_fee_inr),
        other_charges=other_charges_inr,
        total_cost=paid + processing_fee_inr + gst_on(processing_fee_inr) + other_charges_inr,
    )
