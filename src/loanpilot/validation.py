"""Skill 03, validate-loan-details: is a loan record complete, in range and consistent?

Works on a record with the same field names as `loans.csv`, with values as text (as they arrive
from a form or the Document Reader). Returns every problem found, not just the first.
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation

from .dataset.config import AS_OF, EARLIEST_SANCTION
from .simulation import MAX_TENURE_MONTHS

LOAN_TYPES = ("home", "car", "education", "personal", "business")
PURPOSES = ("personal", "business")
RATE_TYPES = ("fixed", "floating")
BENCHMARKS = ("repo", "mclr", "lender_reference_rate")
RESET_MONTHS = {"repo": (3,), "mclr": (6, 12), "lender_reference_rate": (3,)}
MAX_RATE_PCT = Decimal("36")  # D-024
REQUIRED = ("loan_type", "purpose", "sanction_date", "first_emi_date", "sanctioned_amount_inr", "original_tenure_months", "rate_type")


@dataclass(frozen=True)
class Problem:
    field: str
    value: str
    reason: str


def _dec(v: str) -> Decimal | None:
    try:
        d = Decimal(v)
    except (InvalidOperation, TypeError):
        return None
    return d if d.is_finite() else None  # NaN and Infinity are never numbers a loan can have


def _date(v: str) -> date | None:
    try:
        return date.fromisoformat(v)
    except (ValueError, TypeError):
        return None


def _int(v: str) -> int | None:
    try:
        return int(v)
    except (ValueError, TypeError):
        return None


def validate_loan(loan: dict[str, str], today: date = AS_OF) -> list[Problem]:
    """All problems with the record. An empty list means the record is valid."""
    out: list[Problem] = []
    g = lambda k: (loan.get(k) or "").strip()  # noqa: E731

    def bad(field: str, reason: str) -> None:
        out.append(Problem(field, g(field), reason))

    for f in REQUIRED:
        if not g(f):
            bad(f, "missing")

    lt, purpose, rt, bm = g("loan_type"), g("purpose"), g("rate_type"), g("benchmark_type")
    if lt and lt not in LOAN_TYPES:
        bad("loan_type", f"must be one of {', '.join(LOAN_TYPES)}")
    if purpose and purpose not in PURPOSES:
        bad("purpose", "must be personal or business")
    if lt in LOAN_TYPES and purpose in PURPOSES and (lt == "business") != (purpose == "business"):
        bad("purpose", "a business loan must have purpose business, and only a business loan can")
    if rt and rt not in RATE_TYPES:
        bad("rate_type", "must be fixed or floating")

    amount = _dec(g("sanctioned_amount_inr"))
    if g("sanctioned_amount_inr") and (amount is None or amount <= 0):
        bad("sanctioned_amount_inr", "must be a number above zero")

    if g("processing_fee_paid_inr"):
        fee = _dec(g("processing_fee_paid_inr"))
        if fee is None or fee < 0:
            bad("processing_fee_paid_inr", "must be a number of rupees, 0 or more")

    tenure = _int(g("original_tenure_months"))
    if g("original_tenure_months"):
        if tenure is None or tenure < 1:
            bad("original_tenure_months", "must be a whole number of months, at least 1")
        elif lt in MAX_TENURE_MONTHS and tenure > MAX_TENURE_MONTHS[lt]:
            bad("original_tenure_months", f"the maximum for a {lt} loan is {MAX_TENURE_MONTHS[lt]} months")

    for f in ("spread_pct", "fixed_rate_pct", "part_prepayment_charge_pct", "foreclosure_charge_pct"):
        if g(f):
            v = _dec(g(f))
            if v is None or not Decimal(0) <= v <= MAX_RATE_PCT:
                bad(f, f"must be between 0% and {MAX_RATE_PCT}%")

    sanction, first = _date(g("sanction_date")), _date(g("first_emi_date"))
    for f, d in (("sanction_date", sanction), ("first_emi_date", first)):
        if d is not None and d.day > 28:
            bad(f, "LoanPilot v1 supports dates on days 1 to 28 of a month only (EMI and reset dates step month by month)")
    if g("sanction_date"):
        if sanction is None:
            bad("sanction_date", "must be a date, YYYY-MM-DD")
        else:
            if sanction > today:
                bad("sanction_date", "is in the future")
            if sanction < EARLIEST_SANCTION:
                bad("sanction_date", f"loans before {EARLIEST_SANCTION.isoformat()} are out of scope")
    if g("first_emi_date"):
        if first is None:
            bad("first_emi_date", "must be a date, YYYY-MM-DD")
        elif sanction is not None and first <= sanction:
            bad("first_emi_date", "must be after the sanction date")

    lock_in = _int(g("lock_in_months") or "0")
    if lock_in is None or lock_in < 0:
        bad("lock_in_months", "must be a whole number of months, 0 or more")
    elif tenure is not None and lock_in > tenure:
        bad("lock_in_months", "cannot be longer than the loan")

    moratorium = _int(g("moratorium_months") or "0")
    if moratorium is None or moratorium < 0:
        bad("moratorium_months", "must be a whole number, 0 or more")
    elif moratorium > 0 and lt != "education":
        bad("moratorium_months", "only education loans have a moratorium")

    if rt == "floating":
        for f in ("benchmark_type", "spread_pct", "reset_frequency_months"):
            if not g(f):
                bad(f, "missing (needed for a floating loan)")
        if g("fixed_rate_pct"):
            bad("fixed_rate_pct", "a floating loan has no fixed rate")
        if bm and bm not in BENCHMARKS:
            bad("benchmark_type", f"must be one of {', '.join(BENCHMARKS)}")
        reset = _int(g("reset_frequency_months"))
        if bm in RESET_MONTHS and g("reset_frequency_months") and reset not in RESET_MONTHS[bm]:
            bad("reset_frequency_months", f"a {bm} loan resets every {' or '.join(map(str, RESET_MONTHS[bm]))} months")
    elif rt == "fixed":
        if not g("fixed_rate_pct"):
            bad("fixed_rate_pct", "missing (needed for a fixed loan)")
        for f in ("benchmark_type", "spread_pct", "reset_frequency_months"):
            if g(f):
                bad(f, "a fixed loan has no benchmark, spread or reset")
    return out
