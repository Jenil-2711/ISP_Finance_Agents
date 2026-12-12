"""Skill 20, report-loan-status: where a loan stands on a date."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from ..money import ZERO
from ..rules import AllowedTerms
from ..rates import RateSource
from ..simulation import LoanContract, Prepayment
from .position import position_at, run_off
from .rate_paths import PlanningRates
from .schedule import schedule


@dataclass(frozen=True)
class LoanStatus:
    rate_now_pct: Decimal  # in force on the date
    emi: Decimal
    balance: Decimal
    emis_paid: int
    months_left_at_current_rate: int  # as in loans.csv: at the rate for the next EMI period
    months_left_projected: int  # including resets still to come, benchmarks held at as_of
    interest_paid_so_far: Decimal
    original_tenure_months: int

    @property
    def total_months_now(self) -> int:
        return self.emis_paid + self.months_left_projected

    @property
    def change_from_original_months(self) -> int:
        return self.total_months_now - self.original_tenure_months


def loan_status(contract: LoanContract, base_rates: RateSource, on: date, as_of: date, prepayments: list[Prepayment] | None = None) -> LoanStatus:
    s = schedule(contract, base_rates, prepayments, until=on)
    rates = PlanningRates(base_rates, as_of)
    projected = 0
    if s.outstanding_principal > ZERO:
        # Charges play no part in a status projection, so none are used here.
        not_used = AllowedTerms(ZERO, ZERO, None, (), "status projection only: charges not used")
        projected = run_off(position_at("", contract, rates, on, prepayments, allowed=not_used), rates).months
    return LoanStatus(
        base_rates.loan_rate_on(contract.terms, on), s.emi, s.outstanding_principal, s.emis_paid,
        s.remaining_tenure_months, projected, s.total_interest, contract.original_tenure_months,
    )
