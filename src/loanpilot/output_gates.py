"""Output gates (MCP idea 7): a tool's result is checked before an agent ever sees it.

Input gates already limit what goes in. These gates refuse what comes out when it is impossible:
a number that is not finite, a negative balance, an interest rate above 36%, a tenure of 4,769 months,
or a result too large to hand to a model. A refused result is an error the agent is told about; it
never reaches the model as if it were an answer, and the case should be handed to a person.
"""

import json
import re
from decimal import Decimal, InvalidOperation

MAX_RESULT_CHARS = 40_000
MAX_MONTHS = 1200  # the engine's own month limit
MAX_RATE_PCT = Decimal(36)  # the project-wide ceiling for rates and charges (D-024)

MAX_ABS = Decimal(10) ** 15  # no rupee amount, count or percentage in this project is anywhere near this
RATE_WORDS = ("rate", "spread", "premium", "foreclosure", "prepayment", "charge")  # a *_pct key with one of these is an interest rate or a charge: 0 to 36
NONNEGATIVE = re.compile(
    r"^(?:balance|current_emi|minimum_emi|opening_balance|outstanding\w*|sanctioned_amount|total_cost|total_interest|interest_in_schedule|total_paid|processing_fee|"
    r"monthly_net_income|monthly_expenses|liquid_savings|max_principal|moratorium_interest)$|(?:^|_)emi$")
MONTH_COUNT = re.compile(r"^(?:months?|months_\w+|\w+_months?|tenure\w*)$")  # a count of months (not first_month_saving, which is money)
STRICT_MONTHS = re.compile(r"^(?:months|months_left\w*|\w+_months|tenure\w*|original_tenure\w*)$")
NOT_A_NUMBER = {"nan", "inf", "infinity", "-inf", "-infinity", "+inf", "+infinity", "snan"}


class OutputRefused(ValueError):
    """The tool's result was impossible or too large, so it was not passed on."""


def _number(v) -> Decimal | None:
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return Decimal(str(v))
    if isinstance(v, str):
        if v.strip().lower() in NOT_A_NUMBER:
            raise OutputRefused(f"the result contains a value that is not a number ({v!r})")
        try:
            return Decimal(v)
        except InvalidOperation:
            return None
    return None


def _check_one(here: str, key: str, n: Decimal) -> None:
    if not n.is_finite():
        raise OutputRefused(f"{here} is not a finite number")
    if abs(n) > MAX_ABS:
        raise OutputRefused(f"{here} is {n}, an impossibly large number")
    lower = key.lower()
    if "change" in lower or "diff" in lower:
        return  # a change can be negative; only the size gate applies
    if lower.endswith("_pct") or lower == "rate":
        if "return" in lower:
            if not Decimal(-100) <= n <= Decimal(1000):
                raise OutputRefused(f"{here} is {n}%, which no return can be")
        elif any(w in lower for w in RATE_WORDS) or lower == "rate":
            if not Decimal(0) <= n <= MAX_RATE_PCT:
                raise OutputRefused(f"{here} is {n}%, outside the 0% to {MAX_RATE_PCT}% an interest rate or charge can be")
        elif not Decimal(-1000) <= n <= Decimal(1000):
            raise OutputRefused(f"{here} is {n}%, which is not a sensible percentage")
    if MONTH_COUNT.match(lower):
        if STRICT_MONTHS.match(lower) and not 0 <= n <= MAX_MONTHS:
            raise OutputRefused(f"{here} is {n} months, which no loan has")
        if not -MAX_MONTHS <= n <= MAX_MONTHS:
            raise OutputRefused(f"{here} is {n} months, which no loan has")
    if NONNEGATIVE.search(lower) and n < 0:
        raise OutputRefused(f"{here} is {n}, and it cannot be negative")


def _walk(node, path: str, key: str = "") -> None:
    if isinstance(node, dict):
        for k, v in node.items():
            _walk(v, f"{path}.{k}" if path else str(k), str(k))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            _walk(v, f"{path}[{i}]", key)  # a list under a rate or month key is checked element by element
    elif isinstance(node, (int, float, str)) and not isinstance(node, bool):
        n = _number(node)
        if n is not None:
            _check_one(path or "the result", key, n)


def check_output(tool_name: str, out: object) -> None:
    """Raise OutputRefused if the result is impossible or too large."""
    try:
        _walk(out, "")
        size = len(json.dumps(out))
    except OutputRefused as exc:
        raise OutputRefused(f"{tool_name} returned an impossible result: {exc}. Do not use it; hand over to a person.") from exc
    if size > MAX_RESULT_CHARS:
        raise OutputRefused(f"{tool_name} returned {size:,} characters, more than the {MAX_RESULT_CHARS:,} allowed. Ask for less.")
