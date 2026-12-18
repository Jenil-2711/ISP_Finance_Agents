"""The Planner (agent 4): priced options in, one recommended option per decision out.

The AI reasons, code enforces (role card: Agents/planner/role-card.md):
  * the AI names an option by its id, so it can only name an option that was really priced;
  * code ranks the options under the person's goal (ranking.py) and accepts only the engine's first choice among
    the options the engine does not flag (not affordable, stretched); anything else is refused and the agent is told why;
  * the AI's reasons are in words only: any digit, number word, fraction or percent sign is refused when they are recorded, and code
    shows the engine's figures for the chosen option beside them, so nothing numeric can come from the AI;
  * "close" options (within Rs 1,000 on total cost) are worked out by code and shown as equal, never by the AI;
  * a value only the person can give is never chosen by the AI (the prepayment amount): the tool refuses and the agent asks;
  * if no option can be recommended, or anything fails, it hands over to a person with a saved checkpoint;
  * the AI also chooses the next step (`choose_next_step`); code accepts only what workflow/routing.py allows (D-039).
The Planner never calculates a figure of its own and never decides: it proposes.
"""

import json
import re
import unicodedata
from dataclasses import dataclass, field, replace
from decimal import Decimal

from ...agent import Budget, HandOver, HandOverNeeded, RunLog, hand_over
from ...engine_tools import build_registry
from ...llm import MODEL_STRONG, LLMClient
from ...role_cards import registry_for_agent
from ...rules import find_breaches
from ...runtime import AgentRuntime
from ...service import LoanPilotService
from ...store import KnownPersonalData, Store, _plain
from ...tools import Tool, ToolError, ToolRegistry
from ...workflow.routing import EXPLAINER, HANDOVER, PLANNER, SCENARIO, Route, route_tool
from ..common import EventTap, given_amount, guarded, own_borrower, own_loan
from ..scenario.scenario import SCENARIO_EVENTS, ScenarioOutcome
from .ranking import CHOICE_TOOLS, DEFAULT_GOAL, GOALS, Candidate, Decision, DecisionBook, close_with, engine_order

MAX_REASONS, MAX_REASON_CHARS = 5, 400
_NUMBER_WORDS = re.compile(
    r"\b(zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|"
    r"sixty|seventy|eighty|ninety|hundreds?|thousands?|millions?|billions?|lakhs?|crores?|half|halves|quarters?|double[ds]?|twice|thrice|triple[ds]?|dozens?|percent|per\s*cent)\b", re.I)


def numbers_in(text: str) -> list[str]:
    """Anything in the text that is a number: a digit (in any script), a fraction, a percent sign, a number word, or an invisible character that could hide one."""
    found = [c for c in text if c.isnumeric() or c == "%" or unicodedata.category(c) == "Cf"]
    return found + [m.group(0) for m in _NUMBER_WORDS.finditer(text)]

SYSTEM = """You are the Planner of LoanPilot. You are given decisions the borrower can make, each with options that the calculation engine has already priced. For each decision you recommend exactly one option and say why. You never calculate, never invent an option and never decide for the person: you propose, and the person decides.
How to work:
- For each decision, call record_recommendation with the decision id, the option id, 1 to 5 short reasons and, if useful, up to 5 things that would change the recommendation. Name an option only by its id.
- The engine has ranked each decision's options under the person's goal. Code accepts only the engine's first choice among options the engine does not flag. If you cannot stand behind it, do not recommend: choose the handover step with choose_next_step and say why.
- Write reasons and "what would change it" in words only: no digits, no number words, no fractions or percent signs, no amounts. Code shows the engine's exact figures for the chosen option beside your words. Say plainly if two options are close, and never show more confidence than the figures support.
- If a tool says it needs something from the person, stop and say what is needed. Never pick an amount yourself.
- When every decision is recorded, call choose_next_step: explainer to go on, scenario if you need more options priced, handover if a person must take over."""


@dataclass(frozen=True)
class PlannerRequest:
    event_type: str
    borrower_id: str
    loan_id: str | None = None
    goal: str | None = None  # the person's goal; None means they gave none, and the default is used and said so
    question: str = ""
    amounts: tuple[Decimal, ...] = ()  # an amount the person named (for the loan-order question)
    scenario: ScenarioOutcome | None = None  # what the Scenario agent priced

    def __post_init__(self):
        if self.event_type not in SCENARIO_EVENTS:
            raise ValueError(f"the Planner handles {', '.join(SCENARIO_EVENTS)}, not {self.event_type!r}")
        if self.goal is not None and self.goal not in GOALS:
            raise ValueError(f"the goal must be one of {GOALS}")

    @property
    def effective_goal(self) -> str:
        return self.goal or DEFAULT_GOAL


@dataclass(frozen=True)
class Recommendation:
    decision: Decision
    recommended: str  # a candidate id
    engine_order: tuple[str, ...]
    close_with: tuple[str, ...]  # options within Rs 1,000 on total cost: shown as equal
    reasons: tuple[str, ...]
    would_change_if: tuple[str, ...] = ()

    @property
    def option(self) -> Candidate:
        return next(c for c in self.decision.candidates if c.id == self.recommended)

    @property
    def figures(self) -> dict:
        """The engine's figures for the recommended option, shown beside the AI's reasons (the AI's words carry none)."""
        o = self.option
        return {"option": o.label, **o.figures, "affordability": o.affordability, "note": o.note}


@dataclass
class PlannerOutcome:
    status: str  # "ready", "needs_information", "wants_more_options" or "handed_over"
    recommendations: tuple[Recommendation, ...] = ()
    goal: str = DEFAULT_GOAL
    goal_note: str = ""  # said to the person when they gave no goal
    rule_notes: tuple[str, ...] = ()  # breaches and unconfirmed rules, as flags for the person (not legal findings)
    needs: tuple[tuple[str, str], ...] = ()
    failed: tuple[tuple[str, str], ...] = ()
    assumptions: tuple[str, ...] = ()  # carried from the Scenario agent
    next_step: str | None = None
    tool_results: tuple[dict, ...] = ()  # the engine's raw results, for the Explainer
    handover: HandOver | None = None
    cost: Decimal = Decimal(0)

    @property
    def ready_for_explainer(self) -> bool:
        return self.status == "ready" and bool(self.recommendations) and self.next_step == EXPLAINER


@dataclass
class PlannerSession:
    """One Planner run: its tools, the decisions found so far, and what has been recorded."""

    request: PlannerRequest
    svc: LoanPilotService
    runtime: AgentRuntime
    route: Route
    book: DecisionBook = field(default_factory=DecisionBook)
    recorded: dict[str, dict] = field(default_factory=dict)
    pool: list[dict] = field(default_factory=list)  # every engine result of the run, handed on to the Explainer
    _ran: bool = False

    # ------------------------------------------------------------ the run
    def run(self, run_id: str) -> PlannerOutcome:
        """Run the Planner. Raises HandOverNeeded when it must stop; use `run_or_hand_over` to save a checkpoint too."""
        req = self.request
        if self._ran:
            raise ValueError("a Planner session runs once; start a new one")
        self._ran = True
        if self.route.current != PLANNER:
            raise ValueError("the Planner runs only when the route is at the Planner step")
        sc = req.scenario
        if sc is not None and sc.status == "needs_information":
            return PlannerOutcome("needs_information", needs=sc.needs, goal=req.effective_goal)  # stop and ask: nothing to plan yet
        if sc is not None and not sc.ready_for_planner:
            raise HandOverNeeded("the Scenario agent has not priced anything the Planner can use", "scenario", "a person must decide how to continue")
        if sc is not None:
            self._decisions_from(sc)
            self.pool.extend(sc.tool_results)
        for d in self.book.decisions:
            if not d.eligible:
                raise HandOverNeeded("no option is affordable: " + "; ".join(f"{w}: {why}" for w, why in d.blocked), "planner", "a person must look at this case")

        with EventTap(self.runtime) as tap:
            result = self.runtime.run(run_id, SYSTEM, self._prompt(), agent="planner")
        needs, failed = tap.sort_errors()
        failed = [f for f in failed if f[0] not in ("record_recommendation", "choose_next_step")]  # the AI's own refused attempts are not the person's business
        self.pool.extend(r for r in result.tool_results if r["tool"] not in ("record_recommendation", "choose_next_step"))

        if self.route.current == HANDOVER:
            raise HandOverNeeded("the Planner chose to hand over to a person: " + (result.text.strip() or "no reason given"), "planner", "a person must decide how to continue")
        if needs:
            return PlannerOutcome("needs_information", needs=tuple(needs), failed=tuple(failed), goal=req.effective_goal, cost=result.cost)
        if not self.book.decisions:
            raise HandOverNeeded("there was nothing to recommend", "planner", "a person must decide how to continue")
        for d in self.book.decisions:
            if not d.eligible:
                raise HandOverNeeded("no option is affordable: " + "; ".join(f"{w}: {why}" for w, why in d.blocked), "planner", "a person must look at this case")
        missing = [d.title for d in self.book.decisions if d.id not in self.recorded]
        if missing and self.route.current != SCENARIO:  # asking for more options first is allowed: the case goes back to Scenario
            raise HandOverNeeded("the Planner did not recommend an option for: " + "; ".join(missing), "planner", "a person must choose")

        goal = req.effective_goal
        recs = tuple(Recommendation(d, r["option_id"], engine_order(d, goal), close_with(d, goal), tuple(r["reasons"]), tuple(r["would_change_if"]))
                     for d in self.book.decisions if d.id in self.recorded for r in [self.recorded[d.id]])
        step = self.route.current if self.route.current != PLANNER else None
        status = "wants_more_options" if step == SCENARIO else "ready"
        return PlannerOutcome(
            status, recs, goal, "" if req.goal else f"You did not tell me a goal, so I used the {DEFAULT_GOAL}.", self._rule_notes(), (), tuple(failed),
            sc.assumptions if sc else (), step, tuple(self.pool), None, result.cost)

    def run_or_hand_over(self, run_id: str, store: Store, log: RunLog, known: KnownPersonalData | None = None) -> PlannerOutcome:
        """Run; on any stop condition save a checkpoint (with what was decided so far) and return a hand-over with a plain reason (skill 45).
        The personal data masked is the runtime's own, unless the caller gives another."""
        try:
            return self.run(run_id)
        except HandOverNeeded as err:
            state = {"done": sorted(self.recorded), "recorded": self.recorded, "decisions": [f"{d.id}: {d.title}" for d in self.book.decisions], "skill": "14 recommend-loan-plan"}
            h = hand_over(store, log, run_id, self.request.question or f"plan the response to a {self.request.event_type}", state, err, known=known or self.runtime.known)
            return PlannerOutcome("handed_over", handover=h, goal=self.request.effective_goal)

    # ------------------------------------------------------------ decisions
    def _decisions_from(self, sc: ScenarioOutcome) -> None:
        for r in sc.tool_results:
            tool, res = r["tool"], r["result"]
            if tool not in CHOICE_TOOLS:
                continue
            owner = res.get("borrower_id") or self.svc.borrower_of(res["loan_id"])
            if owner != self.request.borrower_id:  # priced for someone else: never plan on it
                raise HandOverNeeded(f"the Scenario agent's options are for borrower {owner}, not {self.request.borrower_id}", "planner", "a person must look at this case")
            if tool == "replan_rate_change":
                self.book.add_options(f"Options after the rate change on {res['loan_id']}", res["options"], res["loan_id"])
            elif tool == "replan_part_prepayment":
                p = res["plan"]
                self.book.add_options(f"What to do with ₹{p['amount']} on {res['loan_id']}", [p["no_prepayment"], p["reduce_tenure"], p["reduce_emi"]], res["loan_id"])
            else:
                self.book.add_income_change(res["borrower_id"], res)

    def _prompt(self) -> str:
        goal = self.request.effective_goal
        lines = [f"Event: {self.request.event_type}. Borrower: {self.request.borrower_id}." + (f" Loan: {self.request.loan_id}." if self.request.loan_id else ""),
                 f"The person's goal: {goal}" + ("" if self.request.goal else " (they gave none, so this is the default)") + ".",
                 f"The route is at the Planner step; the steps you may choose next: {', '.join(self.route.allowed_next())}."]
        if self.request.question:
            lines.append(f"The person asks: {self.request.question}")
        if self.request.amounts:
            lines.append("Amounts the person named (rupees): " + ", ".join(str(a) for a in self.request.amounts) + ".")
        if self.book.decisions:
            lines.append("Decisions already priced by the calculation engine (JSON):")
            lines += [json.dumps(self._show(d), default=str) for d in self.book.decisions]
        else:
            lines.append("No decision has been priced yet. If the person asks which loan to pay down first, call prioritise_prepayment.")
        return "\n".join(lines)

    def _show(self, d: Decision) -> dict:
        basis = {"ranking_basis": "yearly return after charges, whatever the goal"} if d.kind == "prepayment_order" else {}
        return {"decision_id": d.id, "title": d.title, **basis, "engine_ranking_best_first": list(engine_order(d, self.request.effective_goal)),
                "options": [{"option_id": c.id, "label": c.label, **c.figures, "affordability": c.affordability, "note": c.note} for c in d.candidates],
                "left_out": [list(x) for x in d.blocked]}

    def _rule_notes(self) -> tuple[str, ...]:
        in_plans = {x["loan_id"] for d in self.book.decisions for c in d.candidates for x in c.figures.get("loans", [])}  # an income-drop plan covers every loan
        loans = sorted({d.loan_id for d in self.book.decisions if d.loan_id} | {c.loan_id for d in self.book.decisions for c in d.candidates if c.loan_id} | in_plans
                       | ({self.request.loan_id} if self.request.loan_id else set()))
        notes = []
        for loan_id in loans:
            row = self.svc.loan_row(loan_id)
            for b in find_breaches(row, self.svc.lender_type[row["lender_id"]]):
                notes.append(f"{loan_id}: the contract term {b.term} may not be allowed by rule {b.rule.rule_id} ({b.detail}). This is a flag for you, not a legal finding; the options above use the charge the rules allow.")
            for rule in self.svc.rules_for_loan(loan_id)["allowed"].rules:
                if rule.status != "verified":
                    notes.append(f"{loan_id}: rule {rule.rule_id} is {rule.status}, not verified against the primary text.")
        return tuple(dict.fromkeys(notes))

    # ------------------------------------------------------------ the recording tool (enforces the engine's ranking)
    def _record(self, decision_id: str, option_id: str, reasons: list, would_change_if: list | None = None) -> dict:
        goal = self.request.effective_goal
        try:
            d = self.book.get(decision_id)
        except KeyError:
            raise ToolError(f"there is no decision {decision_id}; the decisions are {', '.join(x.id for x in self.book.decisions) or 'none yet'}") from None
        if decision_id in self.recorded:
            raise ToolError(f"{decision_id} already has a recommendation")
        cand = next((c for c in d.candidates if c.id == option_id), None)
        if cand is None:
            raise ToolError(f"{option_id} is not an option of {decision_id}; its options are {', '.join(c.id for c in d.candidates)}. Only priced options can be recommended")
        if cand.flagged:
            raise ToolError(f"{cand.label} cannot be recommended: {cand.flagged}")
        order = engine_order(d, goal)
        if not order:
            raise ToolError(f"no option of {decision_id} can be recommended; choose the handover step")
        if option_id != order[0]:
            first = next(c for c in d.candidates if c.id == order[0])
            raise ToolError(f"the engine ranks {first.label} ({first.id}) first under the goal '{goal}', so only that can be recommended. Recommend it, or choose the handover step if you cannot")
        changes = would_change_if or []
        texts = [*reasons, *changes]
        if not 1 <= len(reasons) <= MAX_REASONS or len(changes) > MAX_REASONS or any(not isinstance(t, str) or not t.strip() or len(t) > MAX_REASON_CHARS for t in texts):
            raise ToolError(f"give 1 to {MAX_REASONS} reasons and at most {MAX_REASONS} things that would change it, each a short sentence of at most {MAX_REASON_CHARS} characters")
        nums = numbers_in(" ".join(texts))
        if nums:
            raise ToolError("write the reasons in words only: no digits, number words, fractions or percent signs (found: " + ", ".join(repr(n) for n in dict.fromkeys(nums)) +
                            "). The engine's figures for this option are shown beside your reasons by code")
        self.recorded[decision_id] = {"option_id": option_id, "reasons": [t.strip() for t in reasons], "would_change_if": [t.strip() for t in (would_change_if or [])]}
        return {"recorded": decision_id, "recommended": option_id, "close_with": list(close_with(d, goal))}

    # ------------------------------------------------------------ the loan-order tool registers its own decision
    def _prioritise(self, fn):
        seen: dict[str, dict] = {}

        def run(borrower_id, amount):
            key = f"{borrower_id}:{Decimal(str(amount)).normalize()}"  # 300000 and 300000.0 are the same question
            if key not in seen:
                result = _plain(fn(borrower_id=borrower_id, amount=amount))
                d = self.book.add_prepayment_order(borrower_id, result, Decimal(str(amount)))
                seen[key] = {**result, "decision_id": d.id if d else None, "options": [{"option_id": c.id, "label": c.label} for c in d.candidates] if d else []}
            return seen[key]
        return run


# ---------------------------------------------------------------- the tools this agent may use
def planner_registry(svc: LoanPilotService, request: PlannerRequest, session: PlannerSession) -> ToolRegistry:
    """The tools on the Planner role card and nothing else, each checked against the request."""
    base = registry_for_agent("planner", build_registry(svc))
    tools = []
    for name in base.names():
        tool = base._tools[name]
        props = tool.input_schema.get("properties", {})
        checks = []
        if "loan_id" in props:
            checks.append(lambda a: own_loan(svc, request, a["loan_id"]))
        if "borrower_id" in props:
            checks.append(lambda a: own_borrower(request, a["borrower_id"]))
        if name == "prioritise_prepayment":
            checks.append(lambda a: given_amount(request, a["amount"]))
        fn = guarded(tool.fn, checks) if checks else tool.fn
        if name == "prioritise_prepayment":
            fn = session._prioritise(fn)
        tools.append(replace(tool, fn=fn))
    reg = ToolRegistry(tools)
    schema = {"type": "object", "properties": {
        "decision_id": {"type": "string"}, "option_id": {"type": "string"},
        "reasons": {"type": "array", "items": {"type": "string"}}, "would_change_if": {"type": "array", "items": {"type": "string"}}},
        "required": ["decision_id", "option_id", "reasons"], "additionalProperties": False}
    reg.register(Tool("record_recommendation", "Recommend one option of one decision, with short reasons. Only the engine's first choice among unflagged options is accepted.", schema,
                      session._record, "14 recommend-loan-plan", returns="whether the recommendation was recorded, and which options are close in total cost.", effect="run_state"))
    rt = route_tool(session.route)

    def choose_once(next_step: str, reason: str) -> dict:
        if session.route.current != PLANNER:  # the Planner picks the next step once; it cannot walk the route past its own step
            return {"accepted": False, "why": f"the next step is already {session.route.current}; it cannot be chosen again", "allowed": []}
        return rt.fn(next_step=next_step, reason=reason)

    reg.register(replace(rt, fn=choose_once))
    reg.service = svc
    return reg


def start_planner(client: LLMClient, svc: LoanPilotService, request: PlannerRequest, route: Route, log: RunLog, budget: Budget,
                  known: KnownPersonalData = KnownPersonalData(), *, model: str = MODEL_STRONG, **kw) -> PlannerSession:
    """Build the Planner's runtime and session. `route` is the case's route, already at the Planner step."""
    svc.borrower_row(request.borrower_id)
    if request.loan_id:
        svc.loan_row(request.loan_id)
        own_loan(svc, request, request.loan_id)
    session = PlannerSession(request, svc, None, route)  # type: ignore[arg-type]
    session.runtime = AgentRuntime(client, planner_registry(svc, request, session), log, budget, known, model=model, **kw)
    return session
