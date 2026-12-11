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
