"""A market-wide rate move reported by trusted news, applied by the engine (the news search engine, Refinance Monitor).

The news engine finds a number (a change in points, verified against its quote by code) and hands it here as a `MarketMove`.
The engine applies it; no agent ever does. A move:

  * shifts the benchmarks it names (repo, MCLR, a lender's reference rate) by `delta_pct` from `from_date` on, for every lender,
    so a floating loan on that benchmark gets it at its next reset (as a real bank would apply it) and floating offers move with it;
  * moves fixed offers too, when `fixed_offers` is set (a move for a loan type moves the whole market for that type);
  * never moves a fixed-rate loan itself: its rate is in its contract.

The move starts on the data's as-of date: the frozen data is the app's "today", so news is applied from there, never back into history.
"""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from ..rates import RateSource

BENCHMARKS = ("repo", "mclr", "lender_reference_rate")
MAX_MOVE = Decimal(5)  # points, the same bound as a person's own what-if (run_custom_scenario)


@dataclass(frozen=True)
class MarketMove:
    delta_pct: Decimal  # points up (+) or down (-)
    from_date: date
    benchmarks: frozenset = field(default_factory=frozenset)  # which benchmarks move
    fixed_offers: bool = False  # whether fixed offers move too
    source_url: str = ""
    quote: str = ""

    def __post_init__(self):
        if not isinstance(self.delta_pct, Decimal) or not self.delta_pct.is_finite():
            raise ValueError("a market move must be a finite Decimal")
        if abs(self.delta_pct) > MAX_MOVE:
            raise ValueError(f"a market move of {self.delta_pct} points is outside ±{MAX_MOVE}; stop and report")
        unknown = set(self.benchmarks) - set(BENCHMARKS)
        if unknown:
            raise ValueError(f"unknown benchmarks {sorted(unknown)}")
        if not self.benchmarks and not self.fixed_offers:
            raise ValueError("a market move must move a benchmark or the fixed offers")

    @property
    def fixed_offer_move(self) -> Decimal:
        return self.delta_pct if self.fixed_offers else Decimal(0)


class ShiftedRateSource(RateSource):
    """The data's rates with a market move added to the benchmarks it names, from its date on."""

    def __init__(self, base: RateSource, move: MarketMove):
        super().__init__(base.benchmark, base.internal)
        self.base = base
        self.move = move

    def benchmark_on(self, benchmark_type: str, lender_id: str, d: date) -> Decimal:
        value = self.base.benchmark_on(benchmark_type, lender_id, d)
        if benchmark_type in self.move.benchmarks and d >= self.move.from_date:
            value += self.move.delta_pct
        return value
