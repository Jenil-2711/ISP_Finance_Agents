"""Skill 09, build-amortisation-schedule: every month of a loan, row by row.

Follows exactly the same rules as `loanpilot.simulation.simulate` (docs/data-dictionary.md,
section 7), but keeps every month instead of only the end state. A test checks that both give
the same result for every loan in dataset v1.
"""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from ..dates import add_months
from ..loan_math import emi, months_to_repay, pay_one_month
from ..money import ZERO
from ..rates import RateSource
from ..simulation import MAX_TENURE_MONTHS, LoanContract, Prepayment, moratorium_interest

MONTH_LIMIT = 1200


@dataclass(frozen=True)
class ScheduleRow:
    month: int  # 1 = first EMI
    due_date: date
    rate_pct: Decimal
    opening_balance: Decimal
    interest: Decimal
    payment: Decimal
    principal: Decimal
    closing_balance: Decimal
    emi: Decimal
    emi_raised: bool = False  # skill 26 raised the EMI this month
    prepayment: Decimal = ZERO  # paid right after this month's EMI
    balance_after_prepayment: Decimal | None = None


@dataclass
class Schedule:
    opening_balance: Decimal  # sanctioned amount + moratorium interest
    moratorium_interest: Decimal
    rows: list[ScheduleRow] = field(default_factory=list)
    # State after the last row (same meaning as simulation.LoanState)
    emi: Decimal = ZERO
    outstanding_principal: Decimal = ZERO
    remaining_tenure_months: int = 0
    closed_on: date | None = None

    @property
    def emis_paid(self) -> int:
        return len(self.rows)

    @property
    def total_interest(self) -> Decimal:
        return sum((r.interest for r in self.rows), ZERO)

    @property
    def total_payments(self) -> Decimal:
        return sum((r.payment for r in self.rows), ZERO)

    @property
    def total_prepayments(self) -> Decimal:
        return sum((r.prepayment for r in self.rows), ZERO)


def schedule(
    contract: LoanContract,
    rates: RateSource,
    prepayments: list[Prepayment] | None = None,
    until: date | None = None,
) -> Schedule:
    """Run the loan from its first EMI.

    until=None runs to the last EMI; for dates after `as_of` pass a `PlanningRates` so the
    future rate is a stated assumption. With `until`, stops after the last EMI due on or before it.
    """
    max_tenure = MAX_TENURE_MONTHS[contract.loan_type]
    mor = moratorium_interest(contract, rates)
    balance = contract.sanctioned_amount + mor
    result = Schedule(opening_balance=balance, moratorium_interest=mor)

    first_rate = rates.loan_rate_on(contract.terms, add_months(contract.first_emi_date, -1))
    current_emi = emi(balance, first_rate, contract.original_tenure_months)
    current_rate = first_rate
    pending = sorted(prepayments or [], key=lambda p: p.event_date)

    k = 0
    while True:
        due = add_months(contract.first_emi_date, k)
        if until is not None and due > until:
            break
        if k >= MONTH_LIMIT:
            raise ValueError("loan does not end within the month limit")
        rate = rates.loan_rate_on(contract.terms, add_months(due, -1))
        raised = False
        if rate != current_rate and k > 0:
            needed = emi(balance, rate, max_tenure - k)
            if current_emi < needed:
                current_emi = needed
                raised = True
        current_rate = rate
        opening = balance
        interest, payment, balance = pay_one_month(balance, rate, current_emi)
        k += 1
        row = ScheduleRow(k, due, rate, opening, interest, payment, payment - interest, balance, current_emi, raised)
        if balance == ZERO:
            result.rows.append(row)
            result.emi, result.outstanding_principal, result.remaining_tenure_months = current_emi, ZERO, 0
            result.closed_on = due
            _check_no_pending(pending, until)
            return result

        next_due = add_months(contract.first_emi_date, k)
        prepaid = ZERO
        while pending and pending[0].event_date < next_due:
            p = pending.pop(0)
            if p.event_date < due:
                raise ValueError("prepayment before the first EMI is not supported")
            if p.amount >= balance:
                raise ValueError("prepayment would close the loan")
            next_rate = rates.loan_rate_on(contract.terms, due)
            months_left = months_to_repay(balance, next_rate, current_emi)
            balance -= p.amount
            prepaid += p.amount
            if p.option == "reduce_emi":
                current_emi = emi(balance, next_rate, months_left)
            elif p.option != "reduce_tenure":
                raise ValueError(f"unknown prepayment option {p.option}")
        if prepaid:
            row = ScheduleRow(
                row.month, row.due_date, row.rate_pct, row.opening_balance, row.interest, row.payment,
                row.principal, row.closing_balance, row.emi, row.emi_raised, prepaid, balance,
            )
        result.rows.append(row)

    if pending:
        raise ValueError("prepayment after the schedule end date")
    result.outstanding_principal = balance
    if k == 0:
        result.emi = current_emi
        result.remaining_tenure_months = contract.original_tenure_months
        return result
    next_rate = rates.loan_rate_on(contract.terms, add_months(contract.first_emi_date, k - 1))
    if next_rate != current_rate:
        needed = emi(balance, next_rate, max_tenure - k)
        if current_emi < needed:
            current_emi = needed
    result.emi = current_emi
    result.remaining_tenure_months = months_to_repay(balance, next_rate, current_emi)
    return result


def _check_no_pending(pending: list[Prepayment], until: date | None) -> None:
    if pending and until is None:
        raise ValueError("prepayment after the loan has closed")


def constant_rate_schedule(principal: Decimal, annual_pct: Decimal, months: int, start: date) -> Schedule:
    """A loan at one rate for its whole life: used for offers and for 'what would this cost' checks.

    For a floating offer this assumes the benchmark stays where it is today, which must be stated.
    `start` is the first EMI date.
    """
    if principal < ZERO:
        raise ValueError("the loan amount cannot be negative")
    current_emi = emi(principal, annual_pct, months)
    result = Schedule(opening_balance=principal, moratorium_interest=ZERO)
    balance = principal
    k = 0
    while balance > ZERO:
        if k >= MONTH_LIMIT:
            raise ValueError("loan does not end within the month limit")
        opening = balance
        interest, payment, balance = pay_one_month(balance, annual_pct, current_emi)
        k += 1
        result.rows.append(
            ScheduleRow(k, add_months(start, k - 1), annual_pct, opening, interest, payment, payment - interest, balance, current_emi)
        )
    result.emi = current_emi
    result.closed_on = result.rows[-1].due_date if result.rows else None
    return result
