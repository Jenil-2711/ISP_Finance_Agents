"""Date helpers. Dataset dates never use a day after the 28th, so adding months never needs clamping."""

from datetime import date


def add_months(d: date, months: int) -> date:
    """Return the same day of the month, `months` later (or earlier if negative)."""
    index = d.year * 12 + (d.month - 1) + months
    year, month0 = divmod(index, 12)
    if d.day > 28:
        raise ValueError(f"day {d.day} is above 28: {d}")
    return date(year, month0 + 1, d.day)


def month_start(d: date) -> date:
    return date(d.year, d.month, 1)


def months_between(start: date, end: date) -> int:
    """Whole calendar months from start's month to end's month."""
    return (end.year - start.year) * 12 + (end.month - start.month)


def month_label(d: date) -> str:
    return f"{d.year:04d}-{d.month:02d}"


def parse_month(label: str) -> date:
    year, month = label.split("-")
    return date(int(year), int(month), 1)
