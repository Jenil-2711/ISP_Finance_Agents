"""Core loan arithmetic: EMI, one month of amortisation, and months needed to repay.

Conventions (see docs/assumptions-and-rules.md):
- The monthly rate is the annual percentage rate divided by 1200.
- Interest each month is rounded to the paisa, halves rounded up.
- The EMI is rounded UP to the paisa, so the loan is always repaid within its tenure.
- A residual balance below 1 rupee after a payment is cleared with that payment.
"""

from decimal import Decimal

from .money import ZERO, ceil_paise, to_paise

RESIDUAL_LIMIT = Decimal("1.00")


def monthly_rate(annual_pct: Decimal) -> Decimal:
    return annual_pct / Decimal(1200)


def emi(principal: Decimal, annual_pct: Decimal, months: int) -> Decimal:
    """EMI = P * r * (1+r)^n / ((1+r)^n - 1), rounded up to the paisa."""
    if months <= 0:
        raise ValueError("months must be positive")
    if principal <= ZERO:
        return ZERO
    r = monthly_rate(annual_pct)
    if r == ZERO:
        return ceil_paise(principal / months)
    growth = (1 + r) ** months
    return ceil_paise(principal * r * growth / (growth - 1))


def month_interest(balance: Decimal, annual_pct: Decimal) -> Decimal:
    return to_paise(balance * monthly_rate(annual_pct))


def pay_one_month(balance: Decimal, annual_pct: Decimal, emi_amount: Decimal) -> tuple[Decimal, Decimal, Decimal]:
    """Apply one month. Returns (interest, payment, new balance)."""
    interest = month_interest(balance, annual_pct)
    payment = min(emi_amount, balance + interest)
    new_balance = balance + interest - payment
    if ZERO < new_balance < RESIDUAL_LIMIT:
        payment += new_balance
        new_balance = ZERO
    return interest, payment, new_balance


def months_to_repay(balance: Decimal, annual_pct: Decimal, emi_amount: Decimal, limit: int = 1200) -> int:
    """Months needed to repay `balance` at a constant rate and EMI."""
    if balance <= ZERO:
        return 0
    if emi_amount <= month_interest(balance, annual_pct):
        raise ValueError("EMI does not cover the monthly interest")
    months = 0
    while balance > ZERO:
        _, _, balance = pay_one_month(balance, annual_pct, emi_amount)
        months += 1
        if months > limit:
            raise ValueError("loan does not end within the limit")
    return months
