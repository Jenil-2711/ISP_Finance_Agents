"""Code checks on what the AI reported, and the code filters before it. Numbers are never invented; code does every subtraction.

  * relevant(): the cheap filter that decides whether the AI is called at all (loan-type and rate keywords);
  * verify(): the quote must be in the article, must contain the number, must say the direction, and must match the loan type;
  * to_change(): an absolute rate becomes a change by comparing it with the same source's previous figure (or, failing that, is kept
    for a per-loan comparison marked LOW CONFIDENCE);
  * follow_up(): a bank's change that only passes on an RBI repo move (code finds a repo move of the same size and direction up to
    15 days before; D-065) is not applied to repo-linked loans again;
  * pick(): tier 1 outranks tier 2; the same move reported by several sources is one move.
"""

import re
import unicodedata
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta
from decimal import Decimal

from ..guards import find_numbers
from .read import Reading

KEYWORDS = {
    "repo": ("repo rate", "policy rate", "monetary policy", "policy repo"),
    "home": ("home loan", "housing loan", "housing finance", "mortgage"),
    "car": ("car loan", "auto loan", "vehicle loan", "two-wheeler loan"),
    "education": ("education loan", "student loan", "study loan"),
    "personal": ("personal loan",),
    "business": ("business loan", "msme loan", "msme credit", "working capital loan", "sme loan", "mudra"),
}
RATE_WORDS = ("lending rate", "interest rate", "eblr", "rllr", "mclr", "loan rate", "rate hike", "rate cut", "basis points", "bps")
UP_WORDS = r"\b(increase[ds]?|increasing|raise[ds]?|raising|hike[ds]?|hiking|up(?!\s+to\b)|rise[sn]?|rising|rose|higher|costlier|dearer|revised upward|upward)\b"
DOWN_WORDS = r"\b(decrease[ds]?|cut[s]?|cutting|reduce[ds]?|reducing|lower(?:ed|s)?|down|fall[s]?|fell|slash(?:ed|es)?|cheaper|revised downward|downward)\b"
FOLLOW_UP_DAYS = 15  # the owner's choice: a bank's change of the same size published up to 15 days after a repo move is a follow-up
SAME_MOVE_DAYS = 7  # the same move from several sources within the 7-day news window is one move
MAX_CHANGE = Decimal(5)
KNOWN_MOVE_DAYS = 120  # D-069: a repo change in the news that the data's own moves of the last 120 days already explain is not new
_BPS = re.compile(r"(?<![\d.])(\d+(?:\.\d+)?)[\s-]?(?:bps|bp|basis[\s-]+points?)\b", re.IGNORECASE)
# What did not happen, or may never: a forecast, a poll, a wish or a negation is not a move ("May" the month is written with a capital)
_NOT_A_FACT = re.compile(r"\b(expect\w*|might|could|would|should|likely|unlikely|forecast\w*|predict\w*|project(?:s|ed|ion|ions)|anticipat\w*|poll|hopes?|urge[sd]?|if|unless|"
                         r"not|never|without|instead of|unchanged)\b|n['’]t\b", re.IGNORECASE)
_MAY = re.compile(r"\bmay\b")
_YEAR = re.compile(r"\b(?:19|20)\d{2}\b")


# A newspaper's "from 7.40% onwards" or "compare 36 lenders" is a list of starting prices, not a rate anyone's loan moves to (found live on 23 Dec 2026)
STARTING_PRICE = re.compile(r"\b(?:onwards|as\s+low\s+as|start(?:s|ing)?\s+(?:at|from)|compare[ds]?|comparison|cheapest|lowest|also\s+read|\d+\s+(?:lenders|banks)|up\s+to|between)\b|\bfrom\s+\d", re.IGNORECASE)


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("–", "-").replace("—", "-")
    return re.sub(r"\s+", " ", text).strip().lower()


def relevant(text: str, loan_types: tuple[str, ...] = ()) -> bool:
    """The code filter before any AI: a loan-type or repo keyword, together with a rate word or the source's own loan type."""
    t = _norm(text)
    targets = [k for k, words in KEYWORDS.items() if any(w in t for w in words)]
    rate = any(w in t for w in RATE_WORDS) or "%" in t or "per cent" in t
    return bool(targets or loan_types) and rate


@dataclass(frozen=True)
class Verified:
    target: str
    kind: str  # change or absolute
    value_pct: Decimal  # signed for a change; the level for an absolute rate
    quote: str
    cites_repo_move: bool


class Rejected(ValueError):
    pass


def _numbers_in(quote: str) -> set[Decimal]:
    pct = {f.value for f in find_numbers(quote[:20_000]) if f.kind == "percent" and f.value is not None}
    bps = {Decimal(m.group(1)) / 100 for m in _BPS.finditer(quote)}
    return {abs(Decimal(v)) for v in pct} | bps


def verify(r: Reading, article_title: str, article_text: str, published: date | None = None) -> Verified:
    """Every check is code. A reading that fails any of them is rejected, with the reason. A forecast, a negation or an earlier year's move is not news."""
    quote = r.quote.strip()
    if len(quote) < 15:
        raise Rejected("the quote is too short to be a sentence")
    if _norm(quote) not in _norm(article_text) and _norm(quote) not in _norm(article_title):
        raise Rejected("the quote is not in the article")
    if r.value_pct <= 0:
        raise Rejected("the number must be positive; the direction is separate")
    if r.value_pct not in _numbers_in(quote):
        raise Rejected(f"the quote does not contain {r.value_pct} (as percent or basis points)")
    q = _norm(quote)
    doubt = _NOT_A_FACT.search(quote) or _MAY.search(quote)
    if doubt:
        raise Rejected(f"the quote is not a statement of fact (it says '{doubt.group(0).lower()}')")
    if published and any(int(y) < published.year for y in _YEAR.findall(quote)):
        raise Rejected("the quote is about an earlier year")
    if r.target == "repo" and re.search(r"\breverse[\s-]+repo\b", q):
        raise Rejected("the quote is about the reverse repo rate, or mixes it with the repo rate")
    if r.target == "repo":
        if "repo" not in q:
            raise Rejected("the quote does not mention the repo rate")
    elif not any(w in q or w in _norm(article_title) for w in KEYWORDS[r.target]):
        raise Rejected(f"neither the quote nor the headline names {r.target} loans")
    if r.number_kind == "change":
        up, down = bool(re.search(UP_WORDS, q)), bool(re.search(DOWN_WORDS, q))
        if up == down:
            raise Rejected("the quote does not say clearly whether the rate went up or down")
        said = "up" if up else "down"
        if r.direction != said:
            raise Rejected(f"the AI said {r.direction}; the quote says {said}")
        if r.value_pct > MAX_CHANGE:
            raise Rejected(f"a change of {r.value_pct} points is outside ±{MAX_CHANGE}")
        return Verified(r.target, "change", r.value_pct if up else -r.value_pct, quote, r.cites_repo_move)
    if r.direction != "none":
        raise Rejected("an absolute rate has no direction")
    if not Decimal(0) < r.value_pct < Decimal(30):
        raise Rejected("an absolute rate must be between 0 and 30 percent")
    return Verified(r.target, "absolute", r.value_pct, quote, r.cites_repo_move)


def keep_changes_first(found: list[Verified]) -> list[Verified]:
    """When an article states both a change and a level for the same loan type ("by 25 bps to 5.50 per cent"), the stated change is used."""
    with_change = {v.target for v in found if v.kind == "change"}
    levels: dict[str, set] = {}
    for v in found:
        if v.kind == "absolute":
            levels.setdefault(v.target, set()).add(v.value_pct)
    out, seen = [], set()
    for v in found:
        if v.kind == "absolute" and (v.target in with_change or len(levels[v.target]) > 1):
            continue  # a stated change is used instead; several levels ("from 7.50% to 8.80%") are a range, not one rate to compare with
        key = (v.target, v.kind, v.value_pct)
        if key not in seen:
            seen.add(key)
            out.append(v)
    return out


def to_change(level: Decimal, previous: Decimal | None) -> Decimal | None:
    """An absolute rate minus the same source's previous figure for the same loan type; None when there is no earlier figure."""
    return None if previous is None else level - previous


def follow_up(cites_repo_move: bool, delta: Decimal, published: date, repo_moves: list[tuple[date, Decimal]]) -> tuple[date, Decimal] | None:
    """The repo move this change only passes on, or None: code finds a repo move of exactly the same size and direction published up to
    FOLLOW_UP_DAYS before the article. The AI's `cites_repo_move` is recorded but no longer required (D-065, the owner's choice): a bank's
    rise often follows RBI without the article saying so, and applying both would move the same loan twice. The cost: a bank's own move of
    the same size inside the window is taken as the follow-up and not applied to repo-linked loans again."""
    for d, change in sorted(repo_moves, reverse=True):
        if change == delta and timedelta(0) <= published - d <= timedelta(days=FOLLOW_UP_DAYS):
            return d, change
    return None


def already_in_data(delta: Decimal, published: date, data_moves: list[tuple[date, Decimal]]) -> tuple[date, date] | None:
    """The data's own repo moves that already explain a change in the news, as (first, last) dates, or None (D-069).

    A change is already known if it equals one move, or several moves in a row added up, all taking effect in the KNOWN_MOVE_DAYS
    before the article. An article looking back ("the MPC raised the repo rate by 25 bps in October", "the cumulative 75 bps increase")
    otherwise reads as a new move and is applied twice. The cost, accepted by the owner: a genuinely new move of exactly that size inside
    the window is not applied either."""
    recent = sorted((d, ch) for d, ch in data_moves if timedelta(0) <= published - d <= timedelta(days=KNOWN_MOVE_DAYS))
    for i in range(len(recent)):
        total = Decimal(0)
        for j in range(i, len(recent)):
            total += recent[j][1]
            if total == delta:
                return recent[i][0], recent[j][0]
    return None


@dataclass(frozen=True)
class Candidate:
    """A verified change ready to apply (or a level kept for a per-loan comparison), with everything needed to cite it."""

    target: str
    delta_pct: Decimal | None  # None: an absolute rate with no earlier figure (compared with each loan's rate, LOW CONFIDENCE)
    level_pct: Decimal | None
    tier: int
    source_id: str
    source_name: str
    url: str
    title: str
    quote: str
    published: datetime
    cites_repo_move: bool
    confidence: str = "normal"  # normal or low
    conflict: str = ""


def pick(cands: list[Candidate], applied: list[dict]) -> tuple[list[Candidate], list[tuple[Candidate, str]]]:
    """Which candidates to apply now, and which to drop with the reason.

    Tier 1 outranks tier 2: if they disagree on the same loan type within the 7-day window, the tier 1 number is used and the conflict is
    noted on it. The same move (same loan type, same change) from another source within the window is one move, so it is not applied again.
    A low-confidence level is kept only when no stated change exists for the same loan type."""
    keep: list[Candidate] = []
    drop: list[tuple[Candidate, str]] = []
    window = timedelta(days=SAME_MOVE_DAYS)
    for c in sorted(cands, key=lambda c: (c.tier, c.published)):
        if c.delta_pct is None:
            if any(k.target == c.target and k.delta_pct is not None for k in keep + [c2 for c2 in cands if c2 is not c]):
                drop.append((c, "a stated change for the same loan type is used instead of this level"))
                continue
            if any(k.target == c.target for k in keep):
                drop.append((c, "another published level for the same loan type is already used"))
                continue
            keep.append(c)
            continue
        near_applied = [a for a in applied if a["target"] == c.target and abs(datetime.fromisoformat(a["published"]) - c.published) <= window]
        near_kept = [k for k in keep if k.target == c.target and k.delta_pct is not None and abs(k.published - c.published) <= window]
        if any(Decimal(str(a["delta_pct"])) == c.delta_pct for a in near_applied) or any(k.delta_pct == c.delta_pct for k in near_kept):
            drop.append((c, "the same move was already found in another source"))
            continue
        higher = [k for k in near_kept if k.tier < c.tier] + [a for a in near_applied if int(a["tier"]) < c.tier]
        if higher:
            other = higher[0]
            if isinstance(other, Candidate):  # the tier 1 number is used, and the disagreement is noted on it
                noted = replace(other, conflict=f"a tier {c.tier} source reported {c.delta_pct} points; the tier 1 number is used")
                keep = [noted if k is other else k for k in keep]
            drop.append((c, f"a tier {c.tier} number that disagrees with the tier 1 number ({other.delta_pct if isinstance(other, Candidate) else other['delta_pct']} points); the tier 1 number is used"))
            continue
        lower = [k for k in near_kept if k.tier > c.tier] + [a for a in near_applied if int(a["tier"]) > c.tier]
        if lower:
            other = lower[0]
            note = f"a tier 2 source reported {other.delta_pct if isinstance(other, Candidate) else other['delta_pct']} points; this tier 1 number is used"
            c = replace(c, conflict=note)
            keep = [k for k in keep if k not in lower]
            drop += [(k, "a tier 1 number for the same loan type disagrees and is used instead") for k in lower if isinstance(k, Candidate)]
        keep.append(c)
    return keep, drop
