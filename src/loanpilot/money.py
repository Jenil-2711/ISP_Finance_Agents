"""Money and rate rounding. All money is Decimal, rounded to the paisa."""

from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal

PAISA = Decimal("0.01")
ZERO = Decimal("0")


def to_paise(value: Decimal) -> Decimal:
    """Round to the paisa, halves rounded up."""
    return value.quantize(PAISA, rounding=ROUND_HALF_UP)


def ceil_paise(value: Decimal) -> Decimal:
    """Round up to the next paisa."""
    return value.quantize(PAISA, rounding=ROUND_CEILING)


def round_to(value: Decimal, step: Decimal) -> Decimal:
    """Round to the nearest multiple of step, halves rounded up."""
    return ((value / step).quantize(Decimal("1"), rounding=ROUND_HALF_UP) * step).quantize(PAISA)


def fmt(value: Decimal) -> str:
    """Format money or a rate with exactly 2 decimal places."""
    return f"{to_paise(value):.2f}"


def inr(value) -> str:
    """₹ with Indian digit grouping (₹23,20,968.92); a whole number of rupees drops its .00. Formatting only: an amount with more than two
    decimals is refused rather than rounded, because a shown figure must be the engine's own."""
    x = Decimal(str(value))
    if x != to_paise(x):
        raise ValueError(f"{x} has more than two decimals: money is shown exactly as the engine gave it, never rounded")
    sign = "-" if x < 0 else ""
    whole, _, frac = f"{abs(x):.2f}".partition(".")
    head, rest, groups = whole[-3:], whole[:-3], []
    while rest:
        groups.insert(0, rest[-2:])
        rest = rest[:-2]
    return f"{sign}₹{','.join(groups + [head])}" + ("" if frac == "00" else f".{frac}")

