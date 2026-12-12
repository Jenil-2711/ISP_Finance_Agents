"""Skill 12, check-affordability: can the borrower carry this EMI?

The levels below are the group's proposed values, in use for now (decision D-023).
The result informs the person; it never refuses on their behalf.
"""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from ..money import ZERO
from ..profile import BorrowerProfile

STRETCHED_EMI_SHARE_PCT = Decimal("50")  # proposed (D-023)

OK = "ok"
STRETCHED = "stretched"
NOT_AFFORDABLE = "not affordable"


@dataclass(frozen=True)
class Affordability:
    total_emi: Decimal
    emi_share_pct: Decimal
    spare_money: Decimal
    status: str


def affordability(profile: BorrowerProfile, new_emi: Decimal = ZERO, replaces_loan_id: str | None = None) -> Affordability:
    """All current EMIs (minus the one being replaced, if any) plus `new_emi`, against income."""
    if profile.monthly_net_income <= ZERO:
        raise ValueError("income is zero or missing, so affordability cannot be judged")
    if replaces_loan_id is not None and replaces_loan_id not in {l.loan_id for l in profile.loans}:
        raise ValueError(f"{replaces_loan_id} is not an open loan of {profile.borrower_id}")
    total = sum((l.emi for l in profile.loans if l.loan_id != replaces_loan_id), ZERO) + new_emi
    share = (total * 100 / profile.monthly_net_income).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    spare = profile.monthly_net_income - profile.monthly_expenses - total
    if spare < ZERO:
        status = NOT_AFFORDABLE
    elif share > STRETCHED_EMI_SHARE_PCT:
        status = STRETCHED
    else:
        status = OK
    return Affordability(total, share, spare, status)

FLAGGED = (STRETCHED, NOT_AFFORDABLE)
