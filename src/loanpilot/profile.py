"""Skill 07, build-borrower-profile: a borrower's income, spending, savings and loans in one place."""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from .credit import credit_score_band
from .money import ZERO


@dataclass(frozen=True)
class LoanSummary:
    loan_id: str
    loan_type: str
    rate_type: str
    emi: Decimal
    outstanding_principal: Decimal
    remaining_tenure_months: int


@dataclass(frozen=True)
class BorrowerProfile:
    borrower_id: str
    employment_type: str
    monthly_net_income: Decimal
    monthly_expenses: Decimal
    liquid_savings: Decimal
    credit_score: int
    credit_score_band: str
    loans: tuple[LoanSummary, ...]

    @property
    def total_emi(self) -> Decimal:
        return sum((l.emi for l in self.loans), ZERO)

    @property
    def emi_share_pct(self) -> Decimal:
        """Total EMIs as a % of monthly net income, to 2 decimal places."""
        if self.monthly_net_income <= ZERO:
            raise ValueError("income is zero or missing, so EMI burden cannot be judged")
        return (self.total_emi * 100 / self.monthly_net_income).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    @property
    def spare_money(self) -> Decimal:
        """Income left each month after living costs and all EMIs (can be negative)."""
        return self.monthly_net_income - self.monthly_expenses - self.total_emi


def build_profile(
    borrower: dict[str, str],
    loan_rows: list[dict[str, str]],
    income_override: Decimal | None = None,
) -> BorrowerProfile:
    """Profile on `as_of` from dataset rows. `loan_rows` may hold every loan; only this borrower's open loans are kept.

    `income_override` is for a reported income change or an income scenario.
    """
    income = income_override if income_override is not None else Decimal(borrower["monthly_net_income_inr"])
    if income <= ZERO:
        raise ValueError("income is zero or missing, so EMI burden cannot be judged")
    loans = tuple(
        LoanSummary(
            r["loan_id"], r["loan_type"], r["rate_type"], Decimal(r["emi_inr"]),
            Decimal(r["outstanding_principal_inr"]), int(r["remaining_tenure_months"]),
        )
        for r in sorted(loan_rows, key=lambda r: r["loan_id"])
        if r["borrower_id"] == borrower["borrower_id"] and Decimal(r["outstanding_principal_inr"]) > ZERO
    )
    score = int(borrower["credit_score"])
    return BorrowerProfile(
        borrower_id=borrower["borrower_id"],
        employment_type=borrower["employment_type"],
        monthly_net_income=income,
        monthly_expenses=Decimal(borrower["monthly_expenses_inr"]),
        liquid_savings=Decimal(borrower["liquid_savings_inr"]),
        credit_score=score,
        credit_score_band=credit_score_band(score),
        loans=loans,
    )
