"""Confirmation (skill 04): the borrower settles every field before anything is calculated.

A small state machine: needs_you -> settled -> confirmed, or cancelled at any point.
  * the borrower can edit any value, fill in a missing one, or tick "I checked" on an uncertain one;
  * after every change the engine's loan checks run again over the whole record;
  * Confirm works only when nothing is missing, unchecked or failing a check (ADR 0001);
  * every change is recorded with its old value, new value and reason;
  * cancelling discards the loan: nothing is saved.
"""

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone

from .reader import FOUND, KEYS, MISSING, UNCERTAIN, Draft, FieldReading, _csv_names, dates_in, letter_today, to_loan_record
from ...store import Decision, KnownPersonalData, Store
from ...validation import Problem, validate_loan

ENTERED, CHECKED = "entered by you", "checked by you"
NEEDS_YOU, SETTLED, CONFIRMED, CANCELLED = "needs_you", "settled", "confirmed", "cancelled"


class NotConfirmable(RuntimeError):
    """Confirm was pressed while something is still open."""


_MONEY = {"amount", "processing_fee"}
_PERCENT = {"rate", "part_prepayment_charge", "foreclosure_charge"}
_MONTHS = {"tenure", "moratorium", "reset", "lock_in"}


def as_written(key: str, value: str) -> str:
    """What a person types, in the form the checks use: "Rs. 45,00,000/-" is 4500000, "240 months" is 240, "5/2/2027" is 2027-02-05. Only the way it is
    written changes, never the value: "20 years" and "45 lakh" stay as typed, and the checks ask for months or rupees."""
    v = value.strip()
    if key in _MONEY and (m := re.fullmatch(r"(?i)(?:rs\.?|inr|₹)?\s*(\d[\d,]*(?:\.\d+)?)\s*(?:/-)?", v)):
        return m.group(1).replace(",", "")
    if key in _PERCENT and (m := re.fullmatch(r"(?i)(\d+(?:\.\d+)?)\s*(?:%|percent)\s*(?:p\.?\s*a\.?)?", v)):
        return m.group(1)
    if key in _MONTHS and (m := re.fullmatch(r"(?i)(\d+)\s*(?:months?|mths?)", v)):
        return m.group(1)
    if key in ("sanction_date", "first_emi_date") and len(found := dates_in(v)) == 1:
        return "%04d-%02d-%02d" % next(iter(found))
    if key in ("loan_type", "purpose", "rate_type", "benchmark", "reset"):
        return re.sub(r"\s+(?:loan|rate)$", "", v.lower()) if v.lower() != "lender reference rate" else "lender_reference_rate"
    return v


@dataclass(frozen=True)
class Change:
    key: str
    old: str | None
    new: str | None
    reason: str
    at: str


@dataclass(frozen=True)
class ConfirmedLoan:
    record: dict[str, str]  # field names of loans.csv; only values the paper or the borrower gave
    lender_name: str
    confirmed_at: str
    changes: tuple[Change, ...]
    decision_id: str | None


@dataclass
class Confirmation:
    draft: Draft
    fields: dict[str, FieldReading] = field(init=False)
    changes: list[Change] = field(default_factory=list)
    state: str = field(init=False, default=NEEDS_YOU)
    problems: tuple[Problem, ...] = field(init=False, default=())

    def __post_init__(self):
        self.fields = dict(self.draft.fields)
        self._recheck()

    # -- what the borrower sees
    def _recheck(self) -> None:
        self.problems = tuple(validate_loan(to_loan_record(self.fields), letter_today()))
        if self.state not in (CONFIRMED, CANCELLED):
            self.state = SETTLED if not self.open_items else NEEDS_YOU

    @property
    def open_items(self) -> list[FieldReading]:
        bad = {p.field for p in self.problems}
        return [self.fields[k] for k in KEYS if self.fields[k].status in (MISSING, UNCERTAIN) or _csv_names(k, self.fields) & bad]

    def problem_for(self, key: str) -> str | None:
        bad = {p.field: p.reason for p in self.problems}
        return next((bad[c] for c in _csv_names(key, self.fields) if c in bad), None)

    @property
    def can_confirm(self) -> bool:
        return self.state == SETTLED

    # -- what the borrower does
    def _live(self) -> None:
        if self.state in (CONFIRMED, CANCELLED):
            raise NotConfirmable(f"this loan is already {self.state}")

    def _now(self) -> str:
        return datetime.now(timezone.utc).isoformat(timespec="seconds")

    def edit(self, key: str, value: str, reason: str = "") -> None:
        """Set a value (an edit of a read value, or filling in a missing one). An empty value leaves it missing."""
        self._live()
        if key not in self.fields:
            raise KeyError(f"there is no field {key}")
        value = as_written(key, value)
        old = self.fields[key]
        new = FieldReading(key, old.label, value or None, old.citation, ENTERED if value else MISSING,
                           reason.strip() or ("filled in by you" if old.status == MISSING else "edited by you")) if value else \
            FieldReading(key, old.label, None, "", MISSING, "no value given")
        self.fields[key] = new
        try:
            self._recheck()
        except Exception:
            self.fields[key] = old  # a failed check never leaves a half-applied edit behind
            self._recheck()
            raise
        self.changes.append(Change(key, old.value, new.value, reason.strip() or new.reason, self._now()))

    def check(self, key: str) -> None:
        """The borrower has checked an uncertain value against the paper and accepts it."""
        self._live()
        f = self.fields[key]
        if f.status != UNCERTAIN:
            raise ValueError(f"{f.label} is not uncertain")
        self.fields[key] = FieldReading(key, f.label, f.value, f.citation, CHECKED, f.reason)
        self.changes.append(Change(key, f.value, f.value, "checked against the paper by the borrower", self._now()))
        self._recheck()

    def cancel(self) -> None:
        """Discard the loan: nothing is saved. A confirmed loan cannot be cancelled here."""
        self._live()
        self.state = CANCELLED

    def _view(self) -> Draft:
        return Draft(self.fields, self.problems)

    def ask(self) -> str:
        """What is still needed, from the borrower's current answers (not the first draft)."""
        return self._view().ask()

    def carry_on_anyway(self):
        return self._view().carry_on_anyway()

    def confirm(self, store: Store | None = None, *, known: KnownPersonalData = KnownPersonalData(), borrower_id: str = "new-loan") -> ConfirmedLoan:
        self._live()
        self._recheck()  # never trust an earlier check: validate again at the moment of confirming
        if not self.can_confirm:
            raise NotConfirmable("these are still open: " + ", ".join(f.label for f in self.open_items))
        at = self._now()
        decision_id = None
        if store is not None:
            decision_id = store.record_decision(Decision(
                borrower_id=borrower_id, loan_id="new-loan", event="confirm loan details", options_shown=("confirm", "cancel"),
                recommended="confirm", chosen="confirm", reason="the borrower settled every field",
                engine_version="0.1.0", dataset_version="v1.1",
                numbers_shown={"changed_fields": [c.key for c in self.changes]}), known=known)
        self.state = CONFIRMED
        return ConfirmedLoan(to_loan_record(self.fields), self.fields["lender"].value or "", at, tuple(self.changes), decision_id)
