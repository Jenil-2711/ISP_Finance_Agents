"""Pieces every agent that calls the engine's tools shares: the guards on the person's own values and a tap on the runtime's events.
Shared so the Scenario agent and the Planner enforce exactly the same rules.
"""

from decimal import Decimal

from ..missing import MissingInformation
from ..tools import ToolError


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
            elif e.get("handover"):  # the engine's typed signal (MustHandOver), never a match on words
                raise HandOverNeeded("a calculation could not be completed: " + e["error"], e["tool"], "a person must look at this loan")
            else:
                failed.append((e["tool"], e["error"]))
        return needs, failed
