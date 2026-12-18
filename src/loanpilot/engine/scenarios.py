"""Group E: what-if scenarios (skills 29 code side, 30 and 31).

The AI chooses which scenarios to run (skill 29); `standard_scenarios` gives the group's proposed
default set (decision D-023). The code runs them (skill 30) and lays them side by side (skill 31).
"""

from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal

from ..money import ZERO, ceil_paise
from ..profile import BorrowerProfile
from ..rates import RateSource
from .affordability import FLAGGED, affordability
from .errors import MustHandOver
from .position import Position, run_off
from .rate_paths import BenchmarkShift, PlanningRates


@dataclass(frozen=True)
class Scenario:
    name: str
    benchmark_shift_pct: Decimal = ZERO  # added to every benchmark from `from_date`
    from_date: date | None = None
    emi_change_pct: Decimal = ZERO
    emi_change_inr: Decimal = ZERO  # rupees added to (or taken from) the EMI, after any percentage change
    income_change_pct: Decimal = ZERO


def standard_scenarios(rate_type: str, from_date: date) -> tuple[Scenario, ...]:
    """Proposed default set (D-023): benchmark ±0.25 and ±0.50 points (floating loans only), income -20%, EMI +10%."""
    out = []
    if rate_type == "floating":
        for d in ("0.50", "0.25", "-0.25", "-0.50"):
            sign = "+" if not d.startswith("-") else ""
            out.append(Scenario(f"benchmark {sign}{d} points", Decimal(d), from_date))
    out.append(Scenario("income -20%", income_change_pct=Decimal(-20)))
    out.append(Scenario("EMI +10%", emi_change_pct=Decimal(10)))
    return tuple(out)


@dataclass(frozen=True)
class ScenarioResult:
    name: str
    emi: Decimal
    months: int
    end_date: date
    total_interest: Decimal
    emi_raised: bool
    affordability_status: str | None = None
    error: str | None = None


def run_scenarios(
    pos: Position,
    base_rates: RateSource,
    as_of: date,
    scenarios: tuple[Scenario, ...],
    profile: BorrowerProfile | None = None,
) -> tuple[ScenarioResult, ...]:
    """Skill 30. Base case first, then each scenario. A failed scenario is recorded and the rest carry on."""
    results = [_run(Scenario("base case"), pos, base_rates, as_of, profile)]
    if results[0].error:
        raise MustHandOver(f"the base case fails: {results[0].error}")
    for sc in scenarios:
        results.append(_run(sc, pos, base_rates, as_of, profile))
    return tuple(results)


def _run(sc: Scenario, pos: Position, base_rates: RateSource, as_of: date, profile: BorrowerProfile | None) -> ScenarioResult:
    try:
        shifts = [BenchmarkShift(sc.from_date or as_of, sc.benchmark_shift_pct)] if sc.benchmark_shift_pct else []
        rates = PlanningRates(base_rates, as_of, shifts)
        start_emi = ceil_paise(pos.emi * (1 + sc.emi_change_pct / Decimal(100))) if sc.emi_change_pct else pos.emi
        start_emi += sc.emi_change_inr
        if start_emi <= ZERO:
            raise ValueError(f"the EMI would be {start_emi}: an EMI must be more than zero")
        ro = run_off(pos.with_(emi=start_emi), rates)
        status = None
        if profile is not None:
            income = profile.monthly_net_income * (1 + sc.income_change_pct / Decimal(100))
            p = replace(profile, monthly_net_income=income)
            status = affordability(p, start_emi, replaces_loan_id=pos.loan_id if pos.loan_id in {l.loan_id for l in p.loans} else None).status
        return ScenarioResult(sc.name, start_emi, ro.months, ro.end_date, ro.total_interest, ro.emi_raised, status)
    except ValueError as exc:
        return ScenarioResult(sc.name, ZERO, 0, as_of, ZERO, False, None, str(exc))


@dataclass(frozen=True)
class ScenarioRow:
    result: ScenarioResult
    emi_change: Decimal
    months_change: int
    interest_change: Decimal

    @property
    def fails_affordability(self) -> bool:
        """Skill 31, step 4: mark scenarios that are stretched or not affordable."""
        return self.result.affordability_status in FLAGGED


def compare_scenarios(results: tuple[ScenarioResult, ...]) -> tuple[ScenarioRow, ...]:
    """Skill 31. Base case first, then the scenarios ordered by impact on total interest, largest first."""
    base = results[0]
    rows = [ScenarioRow(r, r.emi - base.emi, r.months - base.months, r.total_interest - base.total_interest)
            for r in results[1:] if r.error is None]
    rows.sort(key=lambda r: (-abs(r.interest_change), r.result.name))
    failed = [ScenarioRow(r, ZERO, 0, ZERO) for r in results[1:] if r.error is not None]
    return (ScenarioRow(base, ZERO, 0, ZERO), *rows, *failed)
