"""Who may decide a case (PPT "Securing your agentic AI app", slide 24: "Approval on a screen only a person can use").

No agent has a tool that decides; this closes the way round it, a program or another person calling the decision's address:
  * on the hosted site, only the signed-in person who started a case may decide it (a case the news engine opened has no starter: any signed-in
    person may, and who it was is recorded);
  * anywhere, an approval PIN can be set (LOANPILOT_APPROVAL_PIN): the person types it with each decision. No agent is ever given it, it is
    never logged or saved, and after five wrong tries decisions wait 15 minutes.
"""

import hmac
import os
import threading
import time

NOT_YOURS = "Only the person who started this case can decide it."
PIN_NEEDED = "Please type the approval PIN. It shows that a person is deciding, not a program."
PIN_WRONG = "That approval PIN is not right. Nothing was decided."
PIN_LOCKED = "Too many wrong PINs. Decisions are locked for 15 minutes. Nothing was decided."
MAX_WRONG, LOCK_SECONDS, MIN_PIN = 5, 15 * 60, 4


class Refused(Exception):
    def __init__(self, status: int, reason: str):
        super().__init__(reason)
        self.status, self.reason = status, reason


class ApprovalGate:
    def __init__(self, store, pin: str | None = None, clock=time.monotonic):
        pin = (pin if pin is not None else os.environ.get("LOANPILOT_APPROVAL_PIN") or "").strip()
        if pin and len(pin) < MIN_PIN:
            raise ValueError(f"LOANPILOT_APPROVAL_PIN must have at least {MIN_PIN} characters")
        self.store, self._pin, self.clock = store, pin, clock
        self._lock, self._wrong, self._until = threading.Lock(), 0, 0.0

    @property
    def pin_needed(self) -> bool:
        return bool(self._pin)

    def state(self, case_id: str, user: str | None) -> dict:
        """For the approval page: may this person decide, and is a PIN needed? None: not known, because the page was read without a login."""
        owner = self.store.owner_of("case", case_id)
        can = True if not owner else None if not user else owner == user
        return {"can_decide": can, "why": NOT_YOURS if can is False else "", "pin_needed": self.pin_needed}

    def check(self, case_id: str, user: str | None, pin: str | None) -> str:
        """Raises Refused, or returns who is deciding, in words, for the decision record."""
        owner = self.store.owner_of("case", case_id)
        if owner and owner != user:
            raise Refused(403, NOT_YOURS)
        if self._pin:
            self._check_pin(pin)
        who = "the signed-in person who started the case" if owner else "a signed-in person" if user else "the person at this computer"
        return who + (", with the approval PIN" if self._pin else "")

    def _check_pin(self, pin: str | None) -> None:
        with self._lock:
            if self.clock() < self._until:
                raise Refused(429, PIN_LOCKED)
            if not pin:
                raise Refused(403, PIN_NEEDED)
            if hmac.compare_digest(str(pin).strip().encode("utf-8"), self._pin.encode("utf-8")):
                self._wrong = 0
                return
            self._wrong += 1
            if self._wrong >= MAX_WRONG:
                self._wrong, self._until = 0, self.clock() + LOCK_SECONDS
                raise Refused(429, PIN_LOCKED)
            raise Refused(403, PIN_WRONG)
