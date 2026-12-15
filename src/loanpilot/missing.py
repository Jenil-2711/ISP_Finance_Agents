"""Missing information (ADR 0001): never assume a value, stop and ask.

When a value the maths needs is not stated and the borrower does not know it, an agent stops,
lists exactly what it needs and waits. It never fills the gap, not even with zero.
"""


class MissingInformation(ValueError):
    """A value needed for a correct answer is missing; carry on only when it is given."""

    def __init__(self, what: str, why: str = ""):
        self.what, self.why = what, why
        super().__init__(f"I need {what} before I can go on." + (f" {why}" if why else ""))


def need_message(items: list[tuple[str, str]]) -> str:
    """Plain words: what is missing, and why each is needed. `items` are (label, reason) pairs."""
    if not items:
        return "Nothing is missing."
    lines = [f"- {label}: {reason}" if reason else f"- {label}" for label, reason in items]
    return "I need these from you before I can go on:\n" + "\n".join(lines)


def why_incomplete_is_misleading(items: list[tuple[str, str]]) -> str:
    """What to say when the borrower asks to carry on without the missing values. It never carries on."""
    names = ", ".join(label for label, _ in items) or "these details"
    return (
        f"I can't go on without {names}. Carrying on with incomplete information would give you a false and misleading answer. If I filled the gap with a guess, even a zero, every figure after it would look exact "
        "and still be wrong: it could show a saving that does not exist, or hide a charge you would pay. A wrong number that looks "
        "certain is worse than no number, because you would make a money decision on it. "
        "Please give me the missing information, and I will carry on straight away."
    )
