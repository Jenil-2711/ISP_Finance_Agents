"""Month-by-month simulation of a loan from sanction to a given date.

Rules (docs/data-dictionary.md, section 7):
- EMIs fall due on the 5th of each month, from the first EMI date.
- The interest for each month uses the rate in force on the first day of that month's period
  (one month before the due date).
- Education loans: during the moratorium, simple interest on the sanctioned amount builds up
  month by month and is added to the principal when the moratorium ends.
- When the rate changes, the EMI stays the same and the tenure changes. If the EMI is then too
  small to repay the loan within the maximum tenure for its type, the EMI is raised to the
  smallest amount that does.
- A part-prepayment is applied right after the last EMI due on or before its date.
"""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from .dates import add_months
from .loan_math import emi, months_to_repay, pay_one_month
from .money import ZERO, to_paise
from .rates import RateSource, RateTerms

MAX_TENURE_MONTHS = {"home": 360, "car": 84, "education": 180, "personal": 60, "business": 120}


@dataclass(frozen=True)
class Prepayment:
    event_date: date
    amount: Decimal
    option: str  # "reduce_tenure" or "reduce_emi"


@dataclass(frozen=True)
class LoanContract:
    loan_type: str
    sanctioned_amount: Decimal
    original_tenure_months: int
    moratorium_months: int
    first_emi_date: date
    terms: RateTerms


@dataclass
class LoanState:
    emi: Decimal
    outstanding_principal: Decimal
    remaining_tenure_months: int
    emis_paid: int
    closed_on: date | None = None
    rates_used: list[Decimal] = field(default_factory=list)


def moratorium_interest(contract: LoanContract, rates: RateSource) -> Decimal:
    """Simple interest on the sanctioned amount over the moratorium."""
    total = ZERO
    months = contract.moratorium_months
    for i in range(months):
        period_start = add_months(contract.first_emi_date, -1 - months + i)
        rate = rates.loan_rate_on(contract.terms, period_start)
        total += to_paise(contract.sanctioned_amount * rate / Decimal(1200))
    return total


def simulate(contract: LoanContract, rates: RateSource, prepayments: list[Prepayment], until: date) -> LoanState:
    """Run the loan from its first EMI up to and including `until`."""
    max_tenure = MAX_TENURE_MONTHS[contract.loan_type]
    balance = contract.sanctioned_amount + moratorium_interest(contract, rates)
    rates_used: list[Decimal] = []

    first_rate = rates.loan_rate_on(contract.terms, add_months(contract.first_emi_date, -1))
    current_emi = emi(balance, first_rate, contract.original_tenure_months)
    current_rate = first_rate
    pending = sorted(prepayments, key=lambda p: p.event_date)

    k = 0
    while True:
        due = add_months(contract.first_emi_date, k)
        if due > until:
            break
        period_start = add_months(due, -1)
        rate = rates.loan_rate_on(contract.terms, period_start)
        rates_used.append(rate)
        if rate != current_rate and k > 0:
            allowed = max_tenure - k
            needed = emi(balance, rate, allowed)
            if current_emi < needed:
                current_emi = needed
        current_rate = rate
        _, _, balance = pay_one_month(balance, rate, current_emi)
        k += 1
        if balance == ZERO:
            return LoanState(current_emi, ZERO, 0, k, closed_on=due, rates_used=rates_used)

        next_due = add_months(contract.first_emi_date, k)
        while pending and pending[0].event_date < next_due:
            prepayment = pending.pop(0)
            if prepayment.event_date < due:
                raise ValueError("prepayment before the first EMI is not supported")
            if prepayment.amount >= balance:
                raise ValueError("prepayment would close the loan")
            next_rate = rates.loan_rate_on(contract.terms, due)
            months_left = months_to_repay(balance, next_rate, current_emi)
            balance -= prepayment.amount
            if prepayment.option == "reduce_emi":
                current_emi = emi(balance, next_rate, months_left)
            elif prepayment.option != "reduce_tenure":
                raise ValueError(f"unknown prepayment option {prepayment.option}")

    if pending:
        raise ValueError("prepayment after the simulation end date")
    if k == 0:
        return LoanState(current_emi, balance, contract.original_tenure_months, 0, rates_used=rates_used)
    next_rate = rates.loan_rate_on(contract.terms, add_months(contract.first_emi_date, k - 1))
    if next_rate != current_rate:
        allowed = max_tenure - k
        needed = emi(balance, next_rate, allowed)
        if current_emi < needed:
            current_emi = needed
    remaining = months_to_repay(balance, next_rate, current_emi)
    return LoanState(current_emi, balance, remaining, k, rates_used=rates_used)
