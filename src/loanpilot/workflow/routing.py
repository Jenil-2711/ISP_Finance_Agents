"""Agent-chosen routing inside a route that code enforces (decision D-039).

The agents choose which step comes next (skill 28, choose-calculations-for-event). Code decides what
is allowed. The agent can pick any next step the table below permits; it can never:

  * skip the Explainer and the number check before a proposal reaches the person;
  * go to the person's approval from anywhere except a passed number check;
  * loop forever (every step has a repeat limit, and the whole route has a step limit);
  * start with a step that does not fit the event.

A refused step is not a crash: the route stays where it was, the agent is told why, and after
`MAX_REFUSALS` refusals the case is handed to a person.
"""

from dataclasses import dataclass, field

from .cases import EVENT_TYPES
from ..tools import Tool

DOCUMENT_READER, MONITOR, SCENARIO, PLANNER, EXPLAINER, NUMBER_CHECK, APPROVAL = (
    "document_reader", "monitor", "scenario", "planner", "explainer", "number_check", "approval")
HANDOVER = "handover"
STEPS = (DOCUMENT_READER, MONITOR, SCENARIO, PLANNER, EXPLAINER, NUMBER_CHECK, APPROVAL, HANDOVER)

START = {
    "letter_uploaded": (DOCUMENT_READER,),
    "rate_change": (MONITOR,), "new_offer": (MONITOR,), "income_change": (MONITOR, SCENARIO), "borrower_question": (MONITOR, SCENARIO, PLANNER),
    "bonus": (MONITOR, SCENARIO),
}
ALLOWED_NEXT = {
    DOCUMENT_READER: (APPROVAL, HANDOVER),  # the borrower's confirmation of the loan details
    MONITOR: (SCENARIO, PLANNER, HANDOVER),
    SCENARIO: (PLANNER, HANDOVER),
    PLANNER: (SCENARIO, EXPLAINER, HANDOVER),  # back to Scenario for more options, or on to the Explainer
    EXPLAINER: (NUMBER_CHECK, HANDOVER),
    NUMBER_CHECK: (EXPLAINER, APPROVAL, HANDOVER),  # back to the Explainer if a number did not match
    APPROVAL: (),
    HANDOVER: (),
}
REPEAT_LIMIT = {MONITOR: 2, SCENARIO: 3, PLANNER: 3, EXPLAINER: 3, NUMBER_CHECK: 3}  # 3 tries then hand over (skill 40)
MAX_STEPS = 14
MAX_REFUSALS = 3
assert set(START) == set(EVENT_TYPES) and set(ALLOWED_NEXT) == set(STEPS)


class RouteError(RuntimeError):
    """The step is not allowed here."""


@dataclass
class Route:
    event_type: str
    steps: list[str] = field(default_factory=list)
    number_check_passed: bool = False
    refusals: int = 0

    def __post_init__(self):
        if self.event_type not in START:
            raise RouteError(f"unknown event type {self.event_type}")

    @property
    def current(self) -> str | None:
        return self.steps[-1] if self.steps else None

    @property
    def is_over(self) -> bool:
        return self.current in (APPROVAL, HANDOVER)

    def allowed_next(self) -> tuple[str, ...]:
        """What the agent may choose now."""
        if self.is_over:
            return ()
        options = START[self.event_type] if not self.steps else ALLOWED_NEXT[self.current]
        out = []
        for s in options:
            if s == HANDOVER:
                out.append(s)
            elif self.steps.count(s) >= REPEAT_LIMIT.get(s, 1):
                continue
            elif s == APPROVAL and self.event_type != "letter_uploaded" and not self.number_check_passed:
                continue
            else:
                out.append(s)
        if len(self.steps) >= MAX_STEPS - 1:
            return (HANDOVER,)  # out of steps: only a hand-over is left
        return tuple(out)

    def choose(self, step: str, reason: str = "") -> str:
        """The agent picks the next step. Raises RouteError if it is not allowed; three refusals hand the case over."""
        if step not in STEPS:
            self._refuse(f"{step!r} is not a step")
        if step not in self.allowed_next():
            self._refuse(f"{step} cannot come {'first' if not self.steps else 'after ' + str(self.current)} here; allowed: {', '.join(self.allowed_next()) or 'none'}")
        self.steps.append(step)
        return step

    def _refuse(self, why: str) -> None:
        self.refusals += 1
        if self.refusals >= MAX_REFUSALS:
            self.steps.append(HANDOVER)
            raise RouteError(f"{why}. Too many refused steps: handed over to a person.")
        raise RouteError(why)

    def record_number_check(self, passed: bool) -> None:
        """The number check ran. Only a passed check can open the way to the person's approval."""
        if self.current != NUMBER_CHECK:
            raise RouteError("a number check result only counts right after the number check step")
        self.number_check_passed = passed

    def can_propose(self) -> bool:
        """A proposal may be put to the person only after the Explainer and a passed number check."""
        return self.event_type == "letter_uploaded" or (
            self.current == APPROVAL and self.number_check_passed and EXPLAINER in self.steps and NUMBER_CHECK in self.steps)


def route_tool(route: Route) -> Tool:
    """The one tool the routing agent uses to say what comes next. Code checks every choice."""
    schema = {"type": "object", "properties": {"next_step": {"type": "string", "enum": list(STEPS)}, "reason": {"type": "string"}},
              "required": ["next_step", "reason"], "additionalProperties": False}

    def choose_next_step(next_step: str, reason: str) -> dict:
        try:
            route.choose(next_step, reason)
        except RouteError as exc:
            return {"accepted": False, "why": str(exc), "allowed": list(route.allowed_next())}
        return {"accepted": True, "now": next_step, "allowed_next": list(route.allowed_next())}

    return Tool("choose_next_step", "Say which step comes next. Only steps the route allows are accepted; the reply tells you what is allowed.", schema, choose_next_step, "28 choose-calculations-for-event",
                returns="whether the step was accepted, and which steps are allowed next.", effect="run_state")
