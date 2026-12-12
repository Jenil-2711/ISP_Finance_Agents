"""Future rate paths for planning.

The dataset has real benchmark history only up to `as_of`. To plan the rest of a loan we need an
assumption about the benchmark after that date. The default assumption, always stated to the
person, is that every benchmark stays at its value on `as_of`. Scenarios add shifts on top.

Resets still happen on the loan's own reset dates, so a benchmark change shortly before `as_of`
still reaches the loan at its next reset.
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from ..rates import RateSource, RateTerms


@dataclass(frozen=True)
class BenchmarkShift:
    """From `from_date` onwards, add `delta_pct` points to every benchmark (repo, MCLR, reference rate)."""

    from_date: date
    delta_pct: Decimal


class PlanningRates(RateSource):
    """A RateSource that holds benchmarks at their `as_of` value after `as_of`, plus any scenario shifts."""

    def __init__(self, base: RateSource, as_of: date, shifts: list[BenchmarkShift] | None = None):
        super().__init__(base.benchmark, base.internal)
        self.base = base
        self.as_of = as_of
        self.shifts = sorted(shifts or [], key=lambda s: s.from_date)

    def benchmark_on(self, benchmark_type: str, lender_id: str, d: date) -> Decimal:
        value = self.base.benchmark_on(benchmark_type, lender_id, min(d, self.as_of))
        for shift in self.shifts:
            if shift.from_date <= d:
                value += shift.delta_pct
        return value

    def loan_rate_on(self, terms: RateTerms, d: date) -> Decimal:
        rate = super().loan_rate_on(terms, d)
        if rate < 0:
            raise ValueError(f"scenario makes the rate negative on {d}")
        return rate
