"""Read synthetic dataset files and turn them into the objects the engine uses."""

import csv
from datetime import date
from decimal import Decimal
from pathlib import Path

from ..rates import BenchmarkHistory, InternalRates, RateSource, RateTerms
from ..simulation import LoanContract, Prepayment

REPO_ROOT = Path(__file__).resolve().parents[3]
DATA_V1 = REPO_ROOT / "data" / "v1"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def opt_decimal(value: str) -> Decimal | None:
    return Decimal(value) if value != "" else None


def opt_int(value: str) -> int | None:
    return int(value) if value != "" else None


def load_rate_source(folder: Path = DATA_V1) -> RateSource:
    benchmark = BenchmarkHistory(
        [(date.fromisoformat(r["effective_date"]), Decimal(r["repo_rate_pct"])) for r in read_csv(folder / "benchmark_rates.csv")]
    )
    internal = InternalRates(
        {
            (r["lender_id"], date.fromisoformat(r["effective_date"])): Decimal(r["rate_pct"])
            for r in read_csv(folder / "lender_internal_rates.csv")
        }
    )
    return RateSource(benchmark, internal)


def contract_from_row(row: dict[str, str]) -> LoanContract:
    terms = RateTerms(
        lender_id=row["lender_id"],
        sanction_date=date.fromisoformat(row["sanction_date"]),
        rate_type=row["rate_type"],
        benchmark_type=row["benchmark_type"] or None,
        spread_pct=opt_decimal(row["spread_pct"]),
        fixed_rate_pct=opt_decimal(row["fixed_rate_pct"]),
        reset_frequency_months=opt_int(row["reset_frequency_months"]),
    )
    return LoanContract(
        loan_type=row["loan_type"],
        sanctioned_amount=Decimal(row["sanctioned_amount_inr"]),
        original_tenure_months=int(row["original_tenure_months"]),
        moratorium_months=opt_int(row["moratorium_months"]) or 0,
        first_emi_date=date.fromisoformat(row["first_emi_date"]),
        terms=terms,
    )


def prepayments_by_loan(events: list[dict[str, str]]) -> dict[str, list[Prepayment]]:
    result: dict[str, list[Prepayment]] = {}
    for e in events:
        if e["event_type"] == "part_prepayment":
            result.setdefault(e["loan_id"], []).append(
                Prepayment(date.fromisoformat(e["event_date"]), Decimal(e["amount_inr"]), e["prepayment_option"])
            )
    return result
