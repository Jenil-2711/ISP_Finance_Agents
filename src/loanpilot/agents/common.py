"""Pieces every agent that calls the engine's tools shares: the guards on the person's own values, the number check on the
agent's words, and a tap on the runtime's events. Shared so the Scenario agent and the Planner enforce exactly the same rules.
"""

import re
from datetime import date
from decimal import Decimal, InvalidOperation

from ..guards import verify_numbers
from ..missing import MissingInformation
from ..tools import ToolError

HAND_OVER_MARKERS = ("the base case fails", "negative amortisation", "hand over")  # the engine's own words for "stop, a person must look"


# ---------------------------------------------------------------- guards on what the agent may ask
def guarded(fn, checks):
    """Wrap a tool function so every check runs on its arguments first. A check raises ToolError or MissingInformation."""
    def run(**args):
        for check in checks:
            check(args)
        return fn(**args)
    return run


def own_loan(svc, request, loan_id):
    if svc.borrower_of(loan_id) != request.borrower_id:
        raise ToolError(f"{loan_id} is not a loan of borrower {request.borrower_id}; ask only about this borrower's loans")


def own_borrower(request, borrower_id):
    if borrower_id != request.borrower_id:
        raise ToolError(f"ask only about borrower {request.borrower_id}")


def same(a, b) -> bool:
    return Decimal(str(a)) == Decimal(str(b))


def given_amount(request, amount):
    """The amount must be one the person named; if they named none, the agent must ask (ADR 0001)."""
    if not request.amounts:
        raise MissingInformation("the amount the person wants to prepay or invest", "The person has not named one. Ask them; never pick an amount.")
    if not any(same(amount, a) for a in request.amounts):
        raise ToolError(f"{amount} is not an amount the person gave; use one of: {', '.join(str(a) for a in request.amounts)}")


# ---------------------------------------------------------------- the runtime's events
class EventTap:
    """Collects the runtime's events during one run, and passes them on to any observer already set."""

    def __init__(self, runtime):
        self.runtime, self.events, self._previous = runtime, [], runtime.observer

    def __enter__(self):
        def watch(event: dict) -> None:
            self.events.append(event)
            if self._previous:
                self._previous(event)
        self.runtime.observer = watch
        return self

    def __exit__(self, *exc):
        self.runtime.observer = self._previous

    def sort_errors(self):
        """(needs, failed): what only the person can give, and every other refusal. Raises HandOverNeeded for an engine hand-over."""
        from ..agent import HandOverNeeded
        needs, failed = [], []
        for e in self.events:
            if e["kind"] != "tool_error":
                continue
            if e.get("needs"):
                item = (e["needs"], "I cannot go on without it. Please ask the person; it is never assumed, not even zero.")
                if item not in needs:
                    needs.append(item)
            elif any(m in e["error"] for m in HAND_OVER_MARKERS):
                raise HandOverNeeded("a calculation could not be completed: " + e["error"], e["tool"], "a person must look at this loan")
            else:
                failed.append((e["tool"], e["error"]))
        return needs, failed


# ---------------------------------------------------------------- the number check: no figure that is in no tool result
def _dec(v) -> Decimal | None:
    if isinstance(v, bool):
        return None
    try:
        return Decimal(str(v))
    except InvalidOperation:
        return None


def figures(results: list[dict], money_given=(), percent_given=()):
    """Every figure the engine returned (kind taken from its key), plus what the person gave. Numbers inside names and notes count for every kind."""
    money: set[Decimal] = set()
    percent: set[Decimal] = set()
    counts: set[Decimal] = set()
    dates: set = set()

    def loose(s: str):
        for m in re.findall(r"\d[\d,]*\.?\d*", s):
            d = _dec(m.replace(",", ""))
            if d is not None:
                money.add(d), percent.add(d), counts.add(d)

    def put(d, key):
        (percent if "pct" in key else counts if "month" in key else money).add(d)

    def walk(node, key=""):
        if isinstance(node, dict):
            for k, v in node.items():
                walk(v, str(k))
        elif isinstance(node, (list, tuple)):
            for v in node:
                walk(v, key)
        elif isinstance(node, str):
            try:
                dates.add(date.fromisoformat(node))
                return
            except ValueError:
                pass
            d = _dec(node)
            if d is not None and re.fullmatch(r"-?\d+(\.\d+)?", node):
                put(d, key)
            else:
                loose(node)
        elif isinstance(node, (int, float)) and not isinstance(node, bool):
            put(_dec(node), key)

    for r in results:
        walk(r.get("result"))
        walk(r.get("arguments"))
    money |= set(money_given)
    percent |= set(percent_given)
    counts |= {d.copy_abs() for d in counts}  # a change in months can be written without its sign
    money |= {d.copy_abs() for d in money}
    return money, percent, {int(c) for c in counts if c == c.to_integral_value()}, dates


def unmatched_numbers(text: str, results: list[dict], money_given=(), percent_given=()) -> tuple[str, ...]:
    """The numbers in `text` that are not an engine figure or one the person gave (empty: the text passes)."""
    money, percent, counts, dates = figures(results, money_given, percent_given)
    check = verify_numbers(text, money=money, percent=percent, counts=counts, dates=dates)
    return tuple(f.text for f in check.unmatched)
