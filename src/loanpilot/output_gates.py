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

RATE_KEYS = re.compile(r"^(?:rate_pct|new_rate_pct|annual_rate_pct|spread_pct|fixed_rate_pct|last_rate_pct|rate_now_pct|current_rate_pct|sanction_rate_pct|assumed_return_pct)$")
MONTH_KEYS = re.compile(r"^(?:months|months_left\w*|\w+_months|tenure\w*)$")
NONNEGATIVE_KEYS = re.compile(
    r"^(?:balance|emi|current_emi|minimum_emi|opening_balance|outstanding\w*|sanctioned_amount|total_cost|total_interest|interest_in_schedule|total_paid|"
    r"processing_fee|monthly_net_income|monthly_expenses|liquid_savings|max_principal|moratorium_interest|spare_money_floor)$")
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


def _walk(node, path: str) -> None:
    if isinstance(node, dict):
        for k, v in node.items():
            here = f"{path}.{k}" if path else str(k)
            _walk(v, here)
            n = _number(v) if not isinstance(v, (dict, list)) else None
            if n is None:
                continue
            if not n.is_finite():
                raise OutputRefused(f"{here} is not a finite number")
            key = str(k)
            if RATE_KEYS.match(key) and not Decimal(0) <= n <= MAX_RATE_PCT:
                raise OutputRefused(f"{here} is {n}%, outside the 0% to {MAX_RATE_PCT}% an interest rate can be")
            if "change" not in key and MONTH_KEYS.match(key) and not 0 <= n <= MAX_MONTHS:
                raise OutputRefused(f"{here} is {n} months, which no loan has")
            if NONNEGATIVE_KEYS.match(key) and n < 0:
                raise OutputRefused(f"{here} is {n}, and it cannot be negative")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            _walk(v, f"{path}[{i}]")
    elif isinstance(node, (int, float, str)):
        n = _number(node)
        if n is not None and not n.is_finite():
            raise OutputRefused(f"{path or 'the result'} is not a finite number")


def check_output(tool_name: str, out: object) -> None:
    """Raise OutputRefused if the result is impossible or too large."""
    try:
        _walk(out, "")
        size = len(json.dumps(out))
    except OutputRefused as exc:
        raise OutputRefused(f"{tool_name} returned an impossible result: {exc}. Do not use it; hand over to a person.") from exc
    if size > MAX_RESULT_CHARS:
        raise OutputRefused(f"{tool_name} returned {size:,} characters, more than the {MAX_RESULT_CHARS:,} allowed. Ask for less.")
