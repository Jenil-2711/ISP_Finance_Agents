"""A case: one event, one proposal, one human decision (plan item 1.4).

Every flow in LoanPilot (a rate change, an income change, a bonus, a better offer, an uploaded letter)
runs as a case. The case is a state machine and the rules are enforced here, in code, so no agent can
skip them:

    new -> analysing -> waiting_for_approval -> approved | changed | rejected
    any step can go to handed_over (a person takes over); handed_over -> analysing resumes it.
    analysing -> paused when the live AI's requests for today are used up (D-066); paused -> analysing continues it from its checkpoint
    when the limit resets (the system does this by itself), and a paused case can still be handed to a person.

  * only a person can approve, change or reject; an agent's attempt is refused;
  * a proposal whose numbers did not pass the number check can never be approved;
  * a change must name an option that was shown, or give a reason; a rejection needs a reason;
  * a decision is final and can be made once;
  * every transition is recorded with who made it, when and why.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone

NEW, ANALYSING, WAITING, APPROVED, CHANGED, REJECTED, HANDED_OVER, FAILED, PAUSED = (
    "new", "analysing", "waiting_for_approval", "approved", "changed", "rejected", "handed_over", "failed", "paused")
TERMINAL = (APPROVED, CHANGED, REJECTED, FAILED)

TRANSITIONS: dict[str, tuple[str, ...]] = {
    NEW: (ANALYSING, HANDED_OVER),
    ANALYSING: (WAITING, HANDED_OVER, FAILED, PAUSED),
    WAITING: (APPROVED, CHANGED, REJECTED, HANDED_OVER),
    HANDED_OVER: (ANALYSING,),
    PAUSED: (ANALYSING, HANDED_OVER),
    APPROVED: (), CHANGED: (), REJECTED: (), FAILED: (),
}
EVENT_TYPES = ("rate_change", "income_change", "bonus", "new_offer", "letter_uploaded", "borrower_question")
ACTORS = ("system", "agent", "person")


class CaseError(RuntimeError):
    """The action is not allowed in this case's current state, or by this actor."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass(frozen=True)
class Transition:
    from_state: str
    to_state: str
    by: str  # system, agent or person
    note: str
    at: str


@dataclass(frozen=True)
class Proposal:
    """What the agents propose: the options shown, the one recommended, and whether every number was verified."""

    options: tuple[str, ...]
    recommended: str
    explanation: str
    numbers_verified: bool

    def __post_init__(self):
        if not isinstance(self.numbers_verified, bool):
            raise CaseError("numbers_verified must be true or false, nothing else")
        if not isinstance(self.options, tuple) or not self.options or not all(isinstance(o, str) and o.strip() for o in self.options):
            raise CaseError("the options must be a non-empty list of names")
        if "rejected" in self.options:
            raise CaseError("'rejected' is reserved and cannot be an option")
        if self.recommended not in self.options:
            raise CaseError("the recommended option must be one of the options shown")
        if not isinstance(self.explanation, str):
            raise CaseError("the explanation must be text")

    @classmethod
    def from_number_check(cls, options: tuple[str, ...], recommended: str, explanation: str, check) -> "Proposal":
        """The normal way to build a proposal: `numbers_verified` comes from the number checker's own result, not from the caller."""
        return cls(tuple(options), recommended, explanation, bool(check.passed))


@dataclass
class Case:
    case_id: str
    borrower_id: str
    event_type: str
    loan_id: str | None = None
    detail: dict = field(default_factory=dict)
    state: str = NEW
    proposal: Proposal | None = None
    decision: dict | None = None
    checkpoint_id: str | None = None
    history: list[Transition] = field(default_factory=list)

    def __post_init__(self):
        if self.event_type not in EVENT_TYPES:
            raise CaseError(f"unknown event type {self.event_type}")

    # ---------------------------------------------------------------- moving
    def _go(self, to: str, by: str, note: str) -> None:
        if by not in ACTORS:
            raise CaseError(f"unknown actor {by}")
        if to not in TRANSITIONS[self.state]:
            raise CaseError(f"a case that is {self.state} cannot become {to}")
        self.history.append(Transition(self.state, to, by, note, _now()))
        self.state = to

    @property
    def is_closed(self) -> bool:
        return self.state in TERMINAL

    def start(self, by: str = "system") -> None:
        self._go(ANALYSING, by, "analysis started")

    def propose(self, proposal: Proposal, by: str = "agent") -> None:
        """The agents are done: put the proposal in front of the person."""
        if by == "person":
            raise CaseError("a proposal comes from the agents, not from a person")
        self._go(WAITING, by, "proposal ready")
        self.proposal = proposal

    def hand_over(self, reason: str, checkpoint_id: str | None = None, by: str = "system") -> None:
        """Stop and give the case to a person. The default when anything fails or is in doubt."""
        if not reason.strip():
            raise CaseError("a hand-over must say why")
        self._go(HANDED_OVER, by, reason)
        self.checkpoint_id = checkpoint_id

    def resume(self, by: str = "person") -> None:
        if self.state != HANDED_OVER:
            raise CaseError("only a handed-over case can be resumed")
        self._go(ANALYSING, by, "resumed from checkpoint " + (self.checkpoint_id or "(none)"))

    def pause(self, reason: str, checkpoint_id: str, by: str = "system") -> None:
        """The live AI's requests for today are used up: stop here, with the work so far in a checkpoint, until the limit resets (D-066)."""
        if not reason.strip() or not checkpoint_id:
            raise CaseError("a pause must say why and name its checkpoint")
        self._go(PAUSED, by, reason)
        self.checkpoint_id = checkpoint_id

    def continue_paused(self, by: str = "system") -> None:
        """The limit has reset: go on from the checkpoint (the steps already done are not done again)."""
        if self.state != PAUSED:
            raise CaseError("only a paused case can be continued")
        self._go(ANALYSING, by, "continued from checkpoint " + (self.checkpoint_id or "(none)") + " after the AI's daily limit reset")

    def fail(self, reason: str, by: str = "system") -> None:
        self._go(FAILED, by, reason)

    # ---------------------------------------------------------------- the person decides
    def decide(self, outcome: str, by: str, chosen: str | None = None, reason: str = "") -> dict:
        """approve, change or reject. Only a person may; only a waiting proposal can be decided; once."""
        if outcome not in ("approve", "change", "reject"):
            raise CaseError("the outcome must be approve, change or reject")
        if by != "person":
            raise CaseError("only a person can approve, change or reject")
        if self.state in (APPROVED, CHANGED, REJECTED):
            raise CaseError("this case has already been decided")
        if self.state != WAITING or self.proposal is None:
            raise CaseError("there is no proposal waiting for a decision")
        reason = reason.strip()
        if outcome != "reject" and not self.proposal.numbers_verified:
            raise CaseError("the numbers in this proposal were not verified against the engine, so it cannot be approved or changed to one of its options; it can only be rejected")
        if outcome == "approve":
            chosen, state = self.proposal.recommended, APPROVED
        elif outcome == "change":
            if not chosen or chosen.strip().lower() == "rejected" or (chosen not in self.proposal.options and not reason):
                raise CaseError("a change must name one of the options shown, or give a reason for a different choice ('rejected' is not a choice)")
            state = CHANGED
        else:
            if not reason:
                raise CaseError("a rejection needs a reason")
            chosen, state = "rejected", REJECTED
        self._go(state, "person", reason or f"{outcome}d: {chosen}")
        self.decision = {"outcome": outcome, "chosen": chosen, "reason": reason, "recommended": self.proposal.recommended,
                         "options_shown": list(self.proposal.options), "at": self.history[-1].at}
        return self.decision

    # ---------------------------------------------------------------- saving
    def to_dict(self) -> dict:
        return {
            "case_id": self.case_id, "borrower_id": self.borrower_id, "loan_id": self.loan_id, "event_type": self.event_type, "detail": self.detail,
            "state": self.state, "checkpoint_id": self.checkpoint_id, "decision": self.decision,
            "proposal": None if self.proposal is None else {"options": list(self.proposal.options), "recommended": self.proposal.recommended,
                                                            "explanation": self.proposal.explanation, "numbers_verified": self.proposal.numbers_verified},
            "history": [{"from": t.from_state, "to": t.to_state, "by": t.by, "note": t.note, "at": t.at} for t in self.history],
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Case":
        """Load a saved case. Everything is checked: a forged state, decision or history is refused, never trusted."""
        try:
            c = cls(str(d["case_id"]), str(d["borrower_id"]), d["event_type"], d.get("loan_id"), dict(d.get("detail") or {}))
            c.state, c.checkpoint_id, c.decision = d["state"], d.get("checkpoint_id"), d.get("decision")
            p = d.get("proposal")
            c.proposal = None if p is None else Proposal(tuple(p["options"]), p["recommended"], p["explanation"], p["numbers_verified"])
            c.history = [Transition(t["from"], t["to"], t["by"], t["note"], t["at"]) for t in d["history"]]
        except (KeyError, TypeError, ValueError) as exc:
            raise CaseError(f"the saved case is not valid: {exc!r}") from exc
        c._check_loaded()
        return c

    def _check_loaded(self) -> None:
        bad = lambda why: (_ for _ in ()).throw(CaseError(f"the saved case is not valid: {why}"))  # noqa: E731
        if self.state not in TRANSITIONS:
            bad(f"unknown state {self.state!r}")
        previous = NEW
        for t in self.history:
            if t.from_state != previous or t.to_state not in TRANSITIONS.get(previous, ()) or t.by not in ACTORS or not isinstance(t.note, str) or not isinstance(t.at, str):
                bad(f"the history does not follow the rules at {t.from_state} -> {t.to_state}")
            previous = t.to_state
        if previous != self.state:
            bad("the history does not end in the case's state")
        if self.state in (WAITING, APPROVED, CHANGED, REJECTED) and self.proposal is None:
            bad("a case that reached a proposal must have one")
        decided = self.state in (APPROVED, CHANGED, REJECTED)
        if not decided:
            if self.decision is not None:
                bad("a case that is not decided has a decision")
            return
        dec = self.decision
        outcome = {APPROVED: "approve", CHANGED: "change", REJECTED: "reject"}[self.state]
        last = self.history[-1]
        if not isinstance(dec, dict) or dec.get("outcome") != outcome or last.by != "person":
            bad("the decision does not match the state or was not made by a person")
        if self.state == APPROVED and not (self.proposal.numbers_verified and dec.get("chosen") == self.proposal.recommended):
            bad("an approval needs a verified proposal and its recommended option")
        if self.state == CHANGED and (not self.proposal.numbers_verified or not dec.get("chosen")):
            bad("a change needs a verified proposal and a choice")
        if self.state == REJECTED and (dec.get("chosen") != "rejected" or not str(dec.get("reason", "")).strip()):
            bad("a rejection needs a reason")
