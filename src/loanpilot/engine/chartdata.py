"""Chart data for the screens (plan item 1.3): ready-to-plot series, all from the engine.

Nothing here calculates anything new. Each function reshapes what the engine already produced into
rows a chart can draw, so the screen never does arithmetic. Money stays Decimal (the API turns it
into text); dates are dates.
"""

from datetime import date
from decimal import Decimal

from ..loan_math import emi as emi_of
from ..money import ZERO
from ..rates import RateSource
from .position import Position, run_off
from .refinance import break_even
from .scenarios import ScenarioRow
from .schedule import Schedule, constant_rate_schedule


def balance_series(s: Schedule) -> list[dict]:
    """The balance after every EMI, from the opening balance (month 0) to the end."""
    out: list[dict] = [{"month": 0, "due_date": None, "balance": s.opening_balance, "emi": None, "rate_pct": None}]
    for r in s.rows:
        out.append({"month": r.month, "due_date": r.due_date, "balance": r.balance_after_prepayment if r.balance_after_prepayment is not None else r.closing_balance,
                    "emi": r.emi, "rate_pct": r.rate_pct})
    return out


def interest_principal_series(s: Schedule) -> list[dict]:
    """Each month's interest, principal and any part-prepayment, and the running totals (the 'where does the money go' chart).

    The running principal includes part-prepayments, so it ends at the opening balance. For an education
    loan the opening balance already includes the interest added during the moratorium (see `loan_charts`).
    """
    out, cum_i, cum_p, cum_pre = [], ZERO, ZERO, ZERO
    for r in s.rows:
        cum_i += r.interest
        cum_p += r.principal
        cum_pre += r.prepayment
        out.append({"month": r.month, "due_date": r.due_date, "interest": r.interest, "principal": r.principal, "prepayment": r.prepayment,
                    "paid": r.payment + r.prepayment, "cumulative_interest": cum_i, "cumulative_prepaid": cum_pre,
                    "cumulative_principal": cum_p + cum_pre})
    return out


def emi_vs_tenure(principal: Decimal, annual_pct: Decimal, tenures: list[int]) -> list[dict]:
    """For each tenure in months: the EMI and the total interest (the EMI against tenure trade-off)."""
    out = []
    for n in sorted(set(tenures)):
        e = emi_of(principal, annual_pct, n)
        out.append({"months": n, "emi": e, "total_interest": e * n - principal, "total_paid": e * n})
    return out


def breakeven_curve(pos: Position, rates: RateSource, new_rate_pct: Decimal, switching_cost_total: Decimal) -> dict:
    """The running saving from switching, month by month, against the switching cost.

    `break_even_month` is the first month the running saving covers the cost; it is the same month
    `engine.break_even` reports (a test checks this).
    """
    old = run_off(pos, rates)
    new = constant_rate_schedule(pos.balance, new_rate_pct, old.months, pos.next_due)
    rows, cumulative, month = [], ZERO, None
    for m in range(old.months):
        saving = old.payments[m] - new.rows[m].payment
        cumulative += saving
        if month is None and cumulative >= switching_cost_total:
            month = m + 1
        rows.append({"month": m + 1, "monthly_saving": saving, "cumulative_saving": cumulative, "net_of_cost": cumulative - switching_cost_total})
    return {"switching_cost": switching_cost_total, "break_even_month": month if cumulative > ZERO else None, "months_left": old.months, "series": rows}


def scenario_series(rows: tuple[ScenarioRow, ...]) -> list[dict]:
    """The scenario table as chart rows: the base case first, each scenario's change against it."""
    out = []
    for r in rows:
        res = r.result
        out.append({"name": res.name, "emi": res.emi, "months": res.months, "end_date": res.end_date, "total_interest": res.total_interest,
                    "emi_change": r.emi_change, "months_change": r.months_change, "interest_change": r.interest_change,
                    "affordability": res.affordability_status, "fails_affordability": r.fails_affordability, "error": res.error})
    return out
