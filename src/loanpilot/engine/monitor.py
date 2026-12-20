"""Group C: watching loans (skills 15, 16, 17, 18)."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from ..dates import add_months, month_start
from ..rates import RateSource, RateTerms
from .offers import compare_offers
from .position import Position, run_off
from .rate_paths import PlanningRates
from .refinance import BreakEven, Margin, SwitchingCost, break_even, break_even_margin, switching_cost

KIND_TO_BENCHMARK = {"mclr_1y": "mclr", "reference_rate": "lender_reference_rate"}
BENCHMARK_SANE = (Decimal("0"), Decimal("20"))
MIN_MONTHS_TO_SCAN = 12  # proposed (D-023)


# ---------------------------------------------------------------- 15 detect-benchmark-change
@dataclass(frozen=True)
class BenchmarkChange:
    benchmark_type: str
    lender_id: str | None  # None for the repo rate
    effective_date: date
    old_pct: Decimal
    new_pct: Decimal
    affected_loans: tuple[str, ...]

    @property
    def change_pct(self) -> Decimal:
        return self.new_pct - self.old_pct


def benchmark_changes(
    since: date,
    until: date,
    benchmark_rows: list[dict[str, str]],
    internal_rows: list[dict[str, str]],
    loan_rows: list[dict[str, str]],
) -> tuple[BenchmarkChange, ...]:
    """Every benchmark change after `since` up to `until`, with the open floating loans it affects."""
    open_floating = [l for l in loan_rows if l["rate_type"] == "floating" and Decimal(l["outstanding_principal_inr"]) > 0]

    def affected(bt: str, lender: str | None) -> tuple[str, ...]:
        return tuple(sorted(l["loan_id"] for l in open_floating if l["benchmark_type"] == bt and (lender is None or l["lender_id"] == lender)))

    def sane(v: Decimal, what: str) -> Decimal:
        if not BENCHMARK_SANE[0] < v < BENCHMARK_SANE[1]:
            raise ValueError(f"{what}: value {v} is outside {BENCHMARK_SANE}; stop and report")
        return v

    out: list[BenchmarkChange] = []
    repo = sorted((date.fromisoformat(r["effective_date"]), sane(Decimal(r["repo_rate_pct"]), "repo")) for r in benchmark_rows)
    for (d0, v0), (d1, v1) in zip(repo, repo[1:]):
        if since < d1 <= until and v1 != v0:
            out.append(BenchmarkChange("repo", None, d1, v0, v1, affected("repo", None)))

    series: dict[str, list[tuple[date, Decimal, str]]] = {}
    for r in internal_rows:
        series.setdefault(r["lender_id"], []).append((date.fromisoformat(r["effective_date"]), sane(Decimal(r["rate_pct"]), r["lender_id"]), r["rate_kind"]))
    for lender, rows in sorted(series.items()):
        rows.sort()
        for (d0, v0, _), (d1, v1, kind) in zip(rows, rows[1:]):
            if d1 != add_months(d0, 1):
                raise ValueError(f"{lender}: the internal rate series has a gap after {d0}; stop and report")
            if since < d1 <= until and v1 != v0:
                bt = KIND_TO_BENCHMARK[kind]
                out.append(BenchmarkChange(bt, lender, d1, v0, v1, affected(bt, lender)))
        if rows[-1][0] < month_start(until):
            raise ValueError(f"{lender}: no internal rate for {month_start(until)}; stop and report")
    return tuple(sorted(out, key=lambda c: (c.effective_date, c.benchmark_type, c.lender_id or "")))


# ---------------------------------------------------------------- 16 calculate-next-reset-rate
@dataclass(frozen=True)
class ResetInfo:
    current_rate_pct: Decimal
    last_reset: date
    next_reset: date
    next_rate_pct: Decimal

    @property
    def change_pct(self) -> Decimal:
        return self.next_rate_pct - self.current_rate_pct


def next_reset(terms: RateTerms, on: date, base_rates: RateSource, as_of: date) -> ResetInfo:
    """The rate in force on `on`, the next reset date and the rate expected from it (benchmarks held at `as_of`)."""
    if terms.rate_type == "fixed":
        raise ValueError("a fixed-rate loan has no resets")
    rates = PlanningRates(base_rates, as_of)
    last = rates.last_reset_on_or_before(terms, on)
    following = add_months(last, terms.reset_frequency_months)
    return ResetInfo(rates.loan_rate_on(terms, on), last, following, rates.loan_rate_on(terms, following))


# ---------------------------------------------------------------- 17 detect-life-events
@dataclass(frozen=True)
class LifeEvent:
    event_id: str
    event_date: date
    event_type: str
    amount: Decimal | None
    new_monthly_income: Decimal | None
    loan_id: str | None
    prepayment_option: str | None


def new_events(borrower_id: str, since: date, until: date, event_rows: list[dict[str, str]]) -> tuple[LifeEvent, ...]:
    """The borrower's events after `since` up to `until`, oldest first. A bad event raises an error for the person to fix."""
    out = []
    for e in event_rows:
        if e["borrower_id"] != borrower_id:
            continue
        d = date.fromisoformat(e["event_date"])
        if not since < d <= until:
            continue
        kind = e["event_type"]
        amount = Decimal(e["amount_inr"]) if e["amount_inr"] else None
        income = Decimal(e["new_monthly_net_income_inr"]) if e["new_monthly_net_income_inr"] else None
        if kind == "income_change" and income is None:
            raise ValueError(f"{e['event_id']}: income change without the new income")
        if kind in ("bonus", "part_prepayment") and (amount is None or amount <= 0):
            raise ValueError(f"{e['event_id']}: {kind} without an amount")
        if kind == "part_prepayment" and (not e["loan_id"] or e["prepayment_option"] not in ("reduce_tenure", "reduce_emi")):
            raise ValueError(f"{e['event_id']}: part-prepayment needs a loan and an option")
        if kind not in ("income_change", "bonus", "part_prepayment"):
            raise ValueError(f"{e['event_id']}: unknown event type {kind}")
        out.append(LifeEvent(e["event_id"], d, kind, amount, income, e["loan_id"] or None, e["prepayment_option"] or None))
    return tuple(sorted(out, key=lambda x: (x.event_date, x.event_id)))


# ---------------------------------------------------------------- 18 scan-better-offers
@dataclass(frozen=True)
class RefinanceCandidate:
    offer_id: str
    new_rate_pct: Decimal
    cost: SwitchingCost
    break_even: BreakEven
    margin: Margin
    is_teaser: bool


@dataclass(frozen=True)
class ScanResult:
    current_rate_pct: Decimal  # in force on as_of
    months_left: int
    candidates: tuple[RefinanceCandidate, ...]  # offers that pass, best net saving first
    checked: int
    reason: str | None  # why nothing was found, if so


def scan_offers(
    pos: Position,
    base_rates: RateSource,
    as_of: date,
    credit_score: int,
    offers: list[dict[str, str]],
    lender_types: dict[str, str],
    premiums: dict[tuple[str, str], Decimal],
    fixed_move_pct: Decimal = Decimal(0),
) -> ScanResult:
    """Balance-transfer offers that would save money after costs and pass the break-even margin.

    The foreclosure charge on the old loan is the one the rules allow (from the Position).
    """
    rates = PlanningRates(base_rates, as_of)
    current = rates.loan_rate_on(pos.terms, as_of)  # the rate in force today, after any reset this month
    months_left = run_off(pos, rates).months
    if pos.in_lock_in:  # a balance transfer closes the old loan, which the lock-in does not allow yet
        return ScanResult(current, months_left, (), 0, f"in its lock-in until {pos.lock_in_end.isoformat()}; switching is not allowed yet")
    if months_left < MIN_MONTHS_TO_SCAN:
        return ScanResult(current, months_left, (), 0, f"only {months_left} months left; refinancing rarely pays this late")
    comparison = compare_offers(
        amount=pos.balance, months=months_left, loan_type=pos.loan_type, balance_transfer=True, credit_score=credit_score,
        on=as_of, first_emi=pos.next_due, offers=offers, lender_types=lender_types, premiums=premiums, rates=base_rates,
        fixed_move_pct=fixed_move_pct,
    )
    found = []
    cheaper = [o for o in comparison.ranked if o.rate_pct < current]
    for o in cheaper:
        cost = switching_cost(pos.balance, o.processing_fee, o.other_charges, pos.foreclosure_charge_pct)
        be = break_even(pos, rates, o.rate_pct, cost.total)
        m = break_even_margin(be)
        if m.passed:
            found.append(RefinanceCandidate(o.offer_id, o.rate_pct, cost, be, m, o.is_teaser))
    found.sort(key=lambda c: (-c.break_even.net_saving, c.offer_id))
    reason = None
    if not comparison.ranked:
        reason = "no balance-transfer offer is open to this borrower"
    elif not cheaper:
        reason = "no offer has a lower rate than the current loan"
    elif not found:
        reason = "no lower-rate offer passes the break-even check"
    return ScanResult(current, months_left, tuple(found), len(cheaper), reason)
