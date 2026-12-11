"""Interest rate lookups: the repo rate, lenders' internal rates, and a loan's rate on any date."""

from bisect import bisect_right
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from .dates import add_months, month_start


class BenchmarkHistory:
    """RBI repo rate history: the rate in force on any date."""

    def __init__(self, rows: list[tuple[date, Decimal]]):
        self._rows = sorted(rows)
        self._dates = [d for d, _ in self._rows]

    def repo_on(self, d: date) -> Decimal:
        index = bisect_right(self._dates, d) - 1
        if index < 0:
            raise ValueError(f"no repo rate in force on {d}")
        return self._rows[index][1]


class InternalRates:
    """Each lender's MCLR or reference rate, one value per month."""

    def __init__(self, rows: dict[tuple[str, date], Decimal]):
        self._rows = rows  # (lender_id, first day of month) -> rate

    def rate_on(self, lender_id: str, d: date) -> Decimal:
        return self._rows[(lender_id, month_start(d))]


@dataclass(frozen=True)
class RateTerms:
    """The parts of a loan that decide its interest rate."""

    lender_id: str
    sanction_date: date
    rate_type: str  # "fixed" or "floating"
    benchmark_type: str | None  # "repo", "mclr", "lender_reference_rate"
    spread_pct: Decimal | None
    fixed_rate_pct: Decimal | None
    reset_frequency_months: int | None


class RateSource:
    def __init__(self, benchmark: BenchmarkHistory, internal: InternalRates):
        self.benchmark = benchmark
        self.internal = internal

    def benchmark_on(self, benchmark_type: str, lender_id: str, d: date) -> Decimal:
        if benchmark_type == "repo":
            return self.benchmark.repo_on(d)
        if benchmark_type in ("mclr", "lender_reference_rate"):
            return self.internal.rate_on(lender_id, d)
        raise ValueError(f"unknown benchmark type {benchmark_type}")

    def last_reset_on_or_before(self, terms: RateTerms, d: date) -> date:
        """Resets happen every `reset_frequency_months` after the sanction date."""
        if d <= terms.sanction_date:
            return terms.sanction_date
        step = terms.reset_frequency_months
        reset = terms.sanction_date
        while True:
            following = add_months(reset, step)
            if following > d:
                return reset
            reset = following

    def loan_rate_on(self, terms: RateTerms, d: date) -> Decimal:
        """The loan's annual rate in force on date d (the sanction rate for dates before sanction)."""
        if terms.rate_type == "fixed":
            return terms.fixed_rate_pct
        reset = self.last_reset_on_or_before(terms, d)
        return self.benchmark_on(terms.benchmark_type, terms.lender_id, reset) + terms.spread_pct
