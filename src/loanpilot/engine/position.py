"""Where a loan stands on a date, and how it runs from there.

Every re-planning skill (group D) and scenario (group E) starts from a `Position` and runs the
rest of the loan with `run_off`. `run_off` follows the same rules as the schedule: the interest
for each month uses the rate in force at the start of that EMI period, the EMI stays the same when
the rate changes, and the minimum-EMI rule (skill 26, decision D-017) applies.
"""

from dataclasses import dataclass, replace
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from ..dates import add_months
from ..loan_math import emi, pay_one_month
from ..money import ZERO
from ..rates import RateSource, RateTerms
from ..rules import AllowedTerms, allowed_terms, in_lock_in
from ..simulation import MAX_TENURE_MONTHS, LoanContract, Prepayment
from .errors import MustHandOver
from .schedule import MONTH_LIMIT, schedule


@dataclass(frozen=True)
class Position:
    loan_id: str
    loan_type: str
    terms: RateTerms
    original_tenure_months: int
    balance: Decimal
    emi: Decimal
    emis_paid: int
    next_due: date  # the next EMI date
    last_rate_pct: Decimal  # the rate used for the last EMI paid (the first period's rate if none paid)
    as_of: date  # the date this position describes
    # What the rules allow (skill 37), never the raw contract terms:
    part_prepayment_charge_pct: Decimal
    foreclosure_charge_pct: Decimal
    lock_in_end: date | None  # None when no lock-in may apply

    def with_(self, **changes) -> "Position":
        return replace(self, **changes)

    @property
    def in_lock_in(self) -> bool:
        return in_lock_in(self.lock_in_end, self.as_of)


def position_at(
    loan_id: str,
    contract: LoanContract,
    rates: RateSource,
    on: date,
    prepayments: list[Prepayment] | None = None,
    *,
    allowed: AllowedTerms,
) -> Position:
    """The loan's position after the last EMI due on or before `on`.

    `allowed` is the rule check's answer for this loan (`rules.allowed_terms`); it must be given,
    so no re-planning skill can use a charge or lock-in the rules forbid.
    """
    s = schedule(contract, rates, prepayments, until=on)
    if s.outstanding_principal == ZERO:
        raise ValueError(f"{loan_id} is already closed")
    last_rate = s.rows[-1].rate_pct if s.rows else rates.loan_rate_on(contract.terms, add_months(contract.first_emi_date, -1))
    return Position(
        loan_id=loan_id,
        loan_type=contract.loan_type,
        terms=contract.terms,
        original_tenure_months=contract.original_tenure_months,
        balance=s.outstanding_principal,
        emi=s.emi,
        emis_paid=s.emis_paid,
        next_due=add_months(contract.first_emi_date, s.emis_paid),
        last_rate_pct=last_rate,
        as_of=on,
        part_prepayment_charge_pct=allowed.part_prepayment_pct,
        foreclosure_charge_pct=allowed.foreclosure_pct,
        lock_in_end=allowed.lock_in_end,
    )


def position_from_row(
    row: dict[str, str], rates: RateSource, on: date, prepayments: list[Prepayment] | None = None, *, lender_type: str
) -> Position:
    """Position for a `loans.csv` row. Charges and lock-in come from the rule check, not the contract."""
    from ..dataset.io import contract_from_row

    return position_at(row["loan_id"], contract_from_row(row), rates, on, prepayments, allowed=allowed_terms(row, lender_type))


def minimum_emi(balance: Decimal, annual_pct: Decimal, emis_paid: int, loan_type: str, current_emi: Decimal) -> tuple[Decimal, bool]:
    """Skill 26, enforce-minimum-emi. Returns (EMI to use, whether it was raised).

    The EMI must repay the balance within the maximum tenure for the loan type (D-017).
    """
    allowed = MAX_TENURE_MONTHS[loan_type] - emis_paid
    if allowed <= 0:
        raise MustHandOver(f"the loan has reached its {MAX_TENURE_MONTHS[loan_type]}-month maximum; hand over to a person")
    needed = emi(balance, annual_pct, allowed)
    return (needed, True) if current_emi < needed else (current_emi, False)


@dataclass(frozen=True)
class RunOff:
    months: int  # EMIs still to pay
    end_date: date  # date of the last EMI
    total_interest: Decimal  # interest over the rest of the loan
    total_paid: Decimal  # every EMI from now to the end
    final_emi: Decimal  # the EMI at the end (it may have been raised on the way)
    emi_raised: bool
    payments: tuple[Decimal, ...]  # payment in each month, in order


def run_off(pos: Position, rates: RateSource, emi_amount: Decimal | None = None) -> RunOff:
    """Run the rest of the loan from `pos` with this EMI (default: the current EMI).

    Use a `PlanningRates` so the rates after `as_of` are a stated assumption.
    """
    balance = pos.balance
    current_emi = pos.emi if emi_amount is None else emi_amount
    current_rate = pos.last_rate_pct
    k = 0
    interest_total = ZERO
    payments: list[Decimal] = []
    raised_any = False
    while balance > ZERO:
        if k >= MONTH_LIMIT:
            raise ValueError("loan does not end within the month limit")
        due = add_months(pos.next_due, k)
        rate = rates.loan_rate_on(pos.terms, add_months(due, -1))
        paid = pos.emis_paid + k
        if rate != current_rate and paid > 0:
            current_emi, raised = minimum_emi(balance, rate, paid, pos.loan_type, current_emi)
            raised_any = raised_any or raised
        current_rate = rate
        opening = balance
        interest, payment, balance = pay_one_month(balance, rate, current_emi)
        if balance >= opening:
            raise MustHandOver(
                f"the EMI of {current_emi} does not cover the interest of {interest} in month {k + 1}; "
                "the balance would grow (negative amortisation, R3): hand over"
            )
        interest_total += interest
        payments.append(payment)
        k += 1
        if balance > ZERO and pos.emis_paid + k >= MAX_TENURE_MONTHS[pos.loan_type]:
            raise MustHandOver(
                f"with an EMI of {current_emi} the loan would run past the {MAX_TENURE_MONTHS[pos.loan_type]}-month "
                f"maximum for a {pos.loan_type} loan (D-017): hand over"
            )
    return RunOff(
        months=k,
        end_date=add_months(pos.next_due, k - 1) if k else pos.next_due,
        total_interest=interest_total,
        total_paid=sum(payments, ZERO),
        final_emi=current_emi,
        emi_raised=raised_any,
        payments=tuple(payments),
    )


def next_period_rate(pos: Position, rates: RateSource) -> Decimal:
    """The rate for the next EMI period."""
    return rates.loan_rate_on(pos.terms, add_months(pos.next_due, -1))


def _finishes_in(pos: Position, rates: RateSource, e: Decimal, months: int) -> bool:
    """Does EMI `e` repay the loan in `months` EMIs or fewer on its own (no minimum-EMI raise needed)?"""
    try:
        ro = run_off(pos.with_(emi=e), rates)
    except ValueError:  # the EMI does not cover the interest
        return False
    return ro.months <= months and not ro.emi_raised


def emi_to_finish_in(pos: Position, rates: RateSource, months: int) -> Decimal:
    """The smallest EMI (to the paisa) that repays the loan in `months` EMIs or fewer, on this rate
    path, without the minimum-EMI rule having to raise it later.

    The plain EMI formula assumes one rate; resets (up or down) change it, so this searches.
    """
    if months <= 0:
        raise ValueError("months must be positive")
    guess = emi(pos.balance, next_period_rate(pos, rates), months)
    high = guess
    while not _finishes_in(pos, rates, high, months):
        high *= 2
    low = guess - Decimal("0.01")
    step = Decimal("0.01")
    while low > ZERO and _finishes_in(pos, rates, low, months):  # falling rates: the guess may already fit
        high = low
        step *= 2
        low = max(ZERO, low - step)
    # Now low never fits and high always fits: search in whole paise.
    while high - low > Decimal("0.01"):
        mid = ((low + high) / 2).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if mid in (low, high):
            mid = low + Decimal("0.01")
        if _finishes_in(pos, rates, mid, months):
            high = mid
        else:
            low = mid
    return high


def return_on_prepayment(outlay: Decimal, freed: list[Decimal]) -> Decimal:
    """Yearly return (% a year, monthly compounding, like a loan rate) of paying `outlay` now to get
    `freed[m]` back in month m+1. Horizon-free, so loans with different months left compare fairly.
    The return can be negative when the charge costs more than the interest saved."""
    if outlay <= 0:
        raise ValueError("the amount paid in must be more than zero")
    if not any(f > 0 for f in freed):
        raise ValueError("nothing is freed up, so there is no return")

    def pv(r: Decimal) -> Decimal:
        total = ZERO
        factor = Decimal(1)
        for f in freed:
            factor /= 1 + r
            total += f * factor
        return total

    low, high = Decimal("-0.5"), Decimal("0.5")  # monthly rates; pv falls as r rises
    if not pv(high) <= outlay <= pv(low):
        raise ValueError("the return is outside -600% to +600% a year")
    for _ in range(80):
        mid = (low + high) / 2
        if pv(mid) > outlay:
            low = mid
        else:
            high = mid
    return (low * 1200).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
