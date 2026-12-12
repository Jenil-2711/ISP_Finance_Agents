"""Skill 06, link-benchmark-rate: connect a floating loan to its benchmark, spread and resets."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from ..rates import RateSource, RateTerms


@dataclass(frozen=True)
class LinkedRate:
    terms: RateTerms
    benchmark_on_sanction: Decimal | None
    sanction_rate_pct: Decimal
    stated_rate_pct: Decimal | None
    matches_stated_rate: bool | None  # None when no rate was stated


def link_benchmark(terms: RateTerms, rates: RateSource, stated_rate_pct: Decimal | None = None) -> LinkedRate:
    """Check the benchmark history covers the sanction date and work out the sanction rate.

    If the document states a rate that differs from benchmark + spread, `matches_stated_rate` is
    False and the person must be asked.
    """
    if terms.rate_type == "fixed":
        rate = terms.fixed_rate_pct
        bench = None
    else:
        if terms.benchmark_type not in ("repo", "mclr", "lender_reference_rate"):
            raise ValueError(f"unknown benchmark {terms.benchmark_type}")
        try:
            bench = rates.benchmark_on(terms.benchmark_type, terms.lender_id, terms.sanction_date)
        except (KeyError, ValueError) as exc:
            raise ValueError(f"the benchmark history does not cover the sanction date {terms.sanction_date}") from exc
        rate = bench + terms.spread_pct
    match = None if stated_rate_pct is None else stated_rate_pct == rate
    return LinkedRate(terms, bench, rate, stated_rate_pct, match)
