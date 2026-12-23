"""Reliability around every run: skills 45 (hand-over-to-person), 46 (retry-failed-step),
47 (resume from a checkpoint) and 48 (log-and-cap-cost, code part).

Langfuse tracing is added when the AI model is chosen; until then the log is a JSON-lines file,
masked like everything else.
"""

import json
import time
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Callable, TypeVar

from .privacy import mask, mask_structure
from .store import KnownPersonalData, Store, _now, _plain

T = TypeVar("T")


# ---------------------------------------------------------------- 48 log-and-cap-cost
class CostCapReached(RuntimeError):
    """Spending reached the cap: stop and hand over."""


class RunLog:
    also: Callable[[dict], None] | None = None  # a second place every line goes, for all logs: the hosted backend's database (backend/durable_log.py)

    def __init__(self, path: Path, known: KnownPersonalData):
        """`known` is required: names and addresses cannot be found by pattern, so the log must be told them."""
        self.path = Path(path)
        self.known = known
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, run_id: str, skill: str, status: str, **details: object) -> dict:
        entry = {"at": _now(), "run_id": run_id, "skill": skill, "status": status, **_plain(details)}
        entry = mask_structure(entry, self.known.names, self.known.addresses)  # keys and values; stays valid JSON
        line = json.dumps(entry, sort_keys=True)  # personal data never reaches the log
        json.loads(line)  # never write a line that cannot be read back
        with self.path.open("a", encoding="utf-8") as f:
            f.write(line + "\n")
        if RunLog.also:
            RunLog.also(entry)
        return entry

    def entries(self, run_id: str | None = None) -> list[dict]:
        if not self.path.exists():
            return []
        rows = [json.loads(l) for l in self.path.read_text(encoding="utf-8").splitlines() if l]
        return [r for r in rows if run_id is None or r["run_id"] == run_id]


@dataclass
class Budget:
    """Running cost of one run and one day, in rupees (the system uses rupees only, D-051). The caps are an open decision (they depend on the AI model)."""

    cap_per_run: Decimal
    cap_per_day: Decimal
    spent_run: Decimal = Decimal(0)
    spent_day: Decimal = Decimal(0)

    def charge(self, cost: Decimal) -> None:
        if cost < 0:
            raise ValueError("cost cannot be negative")
        self.spent_run += cost
        self.spent_day += cost
        if self.spent_run >= self.cap_per_run:
            raise CostCapReached(f"run cost {self.spent_run} reached the cap of {self.cap_per_run}")
        if self.spent_day >= self.cap_per_day:
            raise CostCapReached(f"today's cost {self.spent_day} reached the cap of {self.cap_per_day}")


# ---------------------------------------------------------------- 45 hand-over-to-person
@dataclass(frozen=True)
class HandOver:
    run_id: str
    reason: str
    asked: str
    done: tuple[str, ...]
    failed: str
    needed: str
    checkpoint_id: str

    @property
    def note(self) -> str:
        done = ", ".join(self.done) if self.done else "nothing yet"
        return (f"I stopped and need you to take over. You asked: {self.asked}. Done so far: {done}. "
                f"What stopped me: {self.reason} ({self.failed}). What I need: {self.needed}.")


class HandOverNeeded(RuntimeError):
    def __init__(self, reason: str, failed: str = "", needed: str = ""):
        super().__init__(reason)
        self.reason, self.failed, self.needed = reason, failed, needed


def hand_over(store: Store, log: RunLog, run_id: str, asked: str, state: dict, err: HandOverNeeded, *, known: KnownPersonalData) -> HandOver:
    """Stop, save a checkpoint, write the note, log it. Never guess to carry on.

    Everything saved is masked first (with `known`), so the hand-over itself can never fail on
    personal data in the question, the state or the reason.
    """
    names, addresses = known.names, known.addresses
    reason = mask(err.reason, names, addresses).text
    safe_state = mask_structure({**state, "stopped": True, "reason": reason}, names, addresses)
    checkpoint_id = store.save_checkpoint(run_id, safe_state, known=known)
    h = HandOver(run_id, reason, mask(asked, names, addresses).text, tuple(mask(d, names, addresses).text for d in state.get("done", ())),
                 mask(err.failed, names, addresses).text or "-", mask(err.needed, names, addresses).text or "please check and decide",
                 checkpoint_id)
    log.write(run_id, "hand-over-to-person", "handed_over", reason=reason, checkpoint=checkpoint_id)
    return h


# ---------------------------------------------------------------- 46 retry-failed-step
class TemporaryError(RuntimeError):
    """A failure worth retrying: a timeout, a rate limit or a server error."""


TEMPORARY = (TemporaryError, TimeoutError, ConnectionError)
RETRY_LIMIT = 3  # proposed (D-023)


def with_retry(
    step: Callable[[], T],
    run_id: str,
    skill: str,
    log: RunLog,
    limit: int = RETRY_LIMIT,
    first_wait: float = 2.0,
    sleep: Callable[[float], None] = time.sleep,
) -> T:
    """Run `step`; retry only temporary errors, waiting 2, 4, 8... seconds; hand over after `limit` tries.

    Any other error (a validation or rule failure) is not retried.
    """
    wait = first_wait
    for attempt in range(1, limit + 1):
        try:
            result = step()
            log.write(run_id, skill, "ok", attempt=attempt)
            return result
        except TEMPORARY as exc:
            log.write(run_id, skill, "temporary_error", attempt=attempt, error=str(exc))
            if attempt == limit:
                raise HandOverNeeded(f"{skill} failed {limit} times", str(exc), "try again later") from exc
            sleep(wait)
            wait *= 2
    raise AssertionError("not reached")


# ---------------------------------------------------------------- 47 resume from a checkpoint
def next_skill(plan: list[str], done: list[str]) -> str | None:
    """The first skill in the plan not done yet (where a resumed run starts)."""
    if done != plan[: len(done)]:
        raise ValueError("the checkpoint does not match this plan")
    return plan[len(done)] if len(done) < len(plan) else None
