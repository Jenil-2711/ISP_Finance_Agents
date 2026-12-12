"""Skill 11, solve-tenure-or-amount: start from an EMI budget."""

from decimal import ROUND_FLOOR, Decimal

from ..loan_math import emi, month_interest, monthly_rate, months_to_repay
from ..money import ZERO
from ..simulation import MAX_TENURE_MONTHS


def tenure_for_emi(principal: Decimal, annual_pct: Decimal, emi_amount: Decimal, loan_type: str | None = None) -> int:
    """Months needed to repay `principal` with this EMI at a constant rate.

    Raises ValueError if the EMI does not cover the first month's interest, or if the months
    needed are above the maximum tenure for `loan_type` (when given).
    """
    if principal <= ZERO:
        return 0
    if emi_amount <= month_interest(principal, annual_pct):
        raise ValueError("the EMI does not cover the first month's interest, so the loan would never end")
    months = months_to_repay(principal, annual_pct, emi_amount)
    if loan_type is not None and months > MAX_TENURE_MONTHS[loan_type]:
        raise ValueError(f"needs {months} months, above the {MAX_TENURE_MONTHS[loan_type]}-month maximum for a {loan_type} loan")
    return months


def max_principal(emi_budget: Decimal, annual_pct: Decimal, months: int) -> Decimal:
    """The largest whole-rupee loan whose EMI (rounded up to the paisa) is not above the budget."""
    if months <= 0:
        raise ValueError("months must be positive")
    if emi_budget <= ZERO:
        return ZERO
    r = monthly_rate(annual_pct)
    if r == ZERO:
        estimate = emi_budget * months
    else:
        growth = (1 + r) ** months
        estimate = emi_budget * (growth - 1) / (r * growth)
    p = estimate.quantize(Decimal("1"), rounding=ROUND_FLOOR)
    # The EMI is rounded up, so step down until it fits, then make sure one rupee more does not.
    while p > ZERO and emi(p, annual_pct, months) > emi_budget:
        p -= 1
    while emi(p + 1, annual_pct, months) <= emi_budget:
        p += 1
    return p
