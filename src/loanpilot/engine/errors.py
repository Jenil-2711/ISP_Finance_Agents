"""Errors the engine raises when it cannot go on and a person must look (not an ordinary refusal)."""


class MustHandOver(ValueError):
    """The calculation cannot be completed: the EMI would not repay the loan (negative amortisation, R3), the loan would run past its maximum
    tenure (D-017), or the base case of a scenario set fails. An agent stops and hands over to a person; it never works around it.
    It is a ValueError, so code that treats any refusal alike still works; agents read the type instead of the words."""
