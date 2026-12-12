"""Skill 02, mask-personal-data: hide personal data before any text reaches the AI or a log.

The lookup table (placeholder -> original) stays with the code. It is never shown, logged or
sent to the AI, and it is left out of the result's printed form.

Names and addresses cannot be recognised by a pattern, so they must be passed in (from the form
or the document header). Everything else below is found by pattern.
"""

import re
from dataclasses import dataclass, field

# Order matters: more specific patterns first, so one value is not caught twice.
# Each pattern marks the part to hide as the group "v"; any label around it is kept.
PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    # Each pattern starts only at the start of a token (the look-behinds), so long text cannot make it slow.
    ("EMAIL", re.compile(r"(?P<v>(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}\b)")),  # needs a letter domain: ROI@8.50% is not an email
    # UPI IDs look like an email without a dot after the @ (ravi@okicici, 9876543210@ybl).
    ("UPI", re.compile(r"(?P<v>(?<![\w.-])[\w.-]{2,}@[a-zA-Z][a-zA-Z0-9]{1,}\b)(?!\.\w)")),
    # GSTIN holds the PAN inside it (2 digits + PAN + 3 characters), so it goes first.
    ("GSTIN", re.compile(r"(?i)(?P<v>(?<![a-z0-9])\d{2}[a-z]{5}\d{4}[a-z][1-9a-z]z[0-9a-z](?![a-z0-9]))")),
    ("PAN", re.compile(r"(?i)(?P<v>(?<![a-z0-9])[a-z]{5}\s?\d{4}\s?[a-z](?![a-z0-9]))")),
    ("IFSC", re.compile(r"(?i)(?P<v>\b[a-z]{4}0(?=[a-z0-9]{0,5}\d)[a-z0-9]{6}\b)")),  # last 6 hold a digit
    ("AADHAAR", re.compile(r"(?P<v>(?<!\d)[2-9]\d{3}[ -]?\d{4}[ -]?\d{4}(?!\d))")),
    # Mobile numbers: 10 digits starting 6-9, in any grouping of spaces or hyphens, with or without
    # +91 / 91 / 0. Not after a currency sign, so an amount such as Rs 75000 25000 is left alone.
    ("MOBILE", re.compile(r"(?P<v>(?<![\d+₹])(?<!Rs )(?<!Rs\.)(?:\+?91[ -]?|0)?[6-9](?:[ -]?\d){9}(?!\d))")),
    # Landlines: STD code 0 + 2-4 digits, then 6-8 digits (080-12345678).
    ("PHONE", re.compile(r"(?P<v>(?<!\d)0\d{2,4}[ -]\d{6,8}(?!\d))")),
    # Account numbers: 9-18 digits after an account label, or any bare run of 11-18 digits
    # (no rupee amount in a loan document is that long, so plain amounts are left alone).
    ("ACCOUNT", re.compile(r"(?i)(?:(?:a/c|account)(?:\s*(?:no|number)\.?)?\s*[:.#-]?\s*)(?P<v>\d{9,18})\b")),
    ("ACCOUNT", re.compile(r"(?P<v>\b\d{11,18}\b)")),
    ("PIN", re.compile(r"(?i)(?:\bpin\s*(?:code)?\s*[:.-]?\s*)(?P<v>[1-9]\d{5})\b")),
]

MAX_TEXT = 300_000  # characters; longer text must be split first


@dataclass(frozen=True)
class MaskResult:
    text: str
    counts: dict[str, int]
    lookup: dict[str, str] = field(repr=False)  # private: placeholder -> original value


def mask(text: str, names: list[str] | tuple[str, ...] | None = None, addresses: list[str] | tuple[str, ...] | None = None) -> MaskResult:
    """Replace personal data with placeholders such as [PAN-1]. The same value always gets the same
    placeholder, whatever its letter case. Names and addresses are matched as whole words only."""
    if len(text) > MAX_TEXT:
        raise ValueError(f"the text is longer than {MAX_TEXT} characters; split it before masking")
    lookup: dict[str, str] = {}
    by_value: dict[tuple[str, str], str] = {}
    counts: dict[str, int] = {}

    def placeholder(kind: str, value: str) -> str:
        plain = re.sub(r"[\s-]", "", value).lower()
        if kind in ("MOBILE", "PAN"):
            plain = re.sub(r"\s", "", plain)
        if kind == "MOBILE":
            plain = re.sub(r"\D", "", plain)[-10:]  # +91 98765 43210 and 09876543210 are one number
        key = (kind, plain)
        if key not in by_value:
            counts[kind] = counts.get(kind, 0) + 1
            n = counts[kind]
            by_value[key] = f"[{kind}]" if kind in ("NAME", "ADDRESS") and n == 1 else f"[{kind}-{n}]"
            lookup[by_value[key]] = value
        return by_value[key]

    for kind, values in (("ADDRESS", addresses or []), ("NAME", names or [])):
        for v in sorted({v.strip() for v in values if v and v.strip()}, key=len, reverse=True):
            pattern = re.compile(r"(?<!\w)" + re.escape(v) + r"(?!\w)", re.IGNORECASE)
            text = pattern.sub(lambda m, k=kind: placeholder(k, m.group(0)), text)

    for kind, pattern in PATTERNS:
        def repl(m: re.Match[str], k: str = kind) -> str:
            whole, start = m.group(0), m.start("v") - m.start(0)
            end = m.end("v") - m.start(0)
            return whole[:start] + placeholder(k, m.group("v")) + whole[end:]
        text = pattern.sub(repl, text)
    return MaskResult(text, counts, lookup)


def mask_structure(obj: object, names=(), addresses=()) -> object:
    """A copy of a dict/list structure with every key and value masked. Numbers are checked as text
    and replaced only if they hide personal data (a phone or account number stored as a number)."""
    if isinstance(obj, dict):
        return {mask_structure(k, names, addresses): mask_structure(v, names, addresses) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [mask_structure(v, names, addresses) for v in obj]
    if isinstance(obj, bool) or obj is None:
        return obj
    if isinstance(obj, (int, float)):
        masked = mask(str(obj), names, addresses).text
        return obj if masked == str(obj) else masked
    if isinstance(obj, str):
        return mask(obj, names, addresses).text
    return obj


def contains_personal_data(obj: object, names=(), addresses=()) -> bool:
    """True if any key or value (numbers included, as text) would be masked."""
    if isinstance(obj, dict):
        return any(contains_personal_data(k, names, addresses) or contains_personal_data(v, names, addresses) for k, v in obj.items())
    if isinstance(obj, (list, tuple)):
        return any(contains_personal_data(v, names, addresses) for v in obj)
    if isinstance(obj, bool) or obj is None:
        return False
    if isinstance(obj, (int, float, str)):
        return bool(mask(str(obj), names, addresses).counts)
    return False
