"""The Scenario agent (agent 3): an event comes in, priced "what if" options come out.

The AI reasons, code enforces (role card: Agents/scenario/role-card.md):
  * the AI chooses WHICH scenarios the event needs and calls the engine's tools; it never calculates;
  * the options table is built by code from the tools' own results, so every figure equals the engine's;
  * a value only the person can give (the investment return, a bonus amount, a new income, a fixed rate) is
    never chosen by the AI: the tool refuses and the agent stops and asks (ADR 0001);
  * the AI may only ask about the borrower in the request, and only with the numbers the person gave;
  * a scenario that fails is recorded and shown, never hidden; a failed base case, an EMI too low to repay the loan,
    or the cost cap ends in a hand-over;
  * the AI's short note is number-checked: a figure that is in no tool result removes the note.
The agent never chooses the best option: that is the Planner's job.
"""

import json
import re
from dataclasses import dataclass, replace
from decimal import Decimal, InvalidOperation

from ...agent import Budget, HandOver, HandOverNeeded, RunLog, hand_over
from ...engine_tools import build_registry
from ...guards import verify_numbers
from ...llm import MODEL_STRONG, LLMClient
from ...missing import MissingInformation
from ...role_cards import registry_for_agent
from ...runtime import AgentRuntime
from ...service import LoanPilotService
from ...store import KnownPersonalData, Store
from ...tools import ToolError, ToolRegistry

SCENARIO_EVENTS = ("rate_change", "income_change", "bonus", "borrower_question")  # the events the route can send to Scenario (workflow/routing.py)
HAND_OVER_MARKERS = ("the base case fails", "negative amortisation", "hand over")  # the engine's own words for "stop, a person must look"
NOTE_LIMIT = 1500

SYSTEM = """You are the Scenario agent of LoanPilot. When something changes in a borrower's life or loan, you choose which "what if" options are needed and have the calculation engine price each one with your tools. You never calculate, never choose the best option (the Planner does that) and never recommend.
How to work:
- Pick only the scenarios the event needs: a rate change needs the rate options and the standard scenario set for a floating loan; an income change needs the income tool; a bonus or a prepayment question needs the prepayment tool and, if the person wants it, the prepay-or-invest comparison. Do not run tools the event does not need.
- Use only the amounts, income and fixed rate the person gave in the request. Never invent one. If a tool says it needs something from the person, stop calling tools and say plainly what is needed.
- If a tool refuses or a scenario fails, say so; do not work around it.
- Finish with a short note (at most 120 words): which options were priced and what assumption each rests on. Use only figures that appear in the tool results, copied exactly. Do not say which option is best."""


@dataclass(frozen=True)
class ScenarioRequest:
    """What the Scenario agent is asked. The amounts and the income are the person's own words, never the AI's."""

    event_type: str
    borrower_id: str
    loan_id: str | None = None
    question: str = ""
    amounts: tuple[Decimal, ...] = ()  # a bonus or prepayment amount the person named
    new_monthly_income: Decimal | None = None  # the new income the person gave
    fixed_rate_pct: Decimal | None = None  # a fixed rate the person wants priced

    def __post_init__(self):
        if self.event_type not in SCENARIO_EVENTS:
            raise ValueError(f"the Scenario agent handles {', '.join(SCENARIO_EVENTS)}, not {self.event_type!r}")

    def text(self) -> str:
        parts = [f"Event: {self.event_type}.", f"Borrower: {self.borrower_id}."]
        if self.loan_id:
            parts.append(f"Loan: {self.loan_id}.")
        if self.question:
            parts.append(f"The person asks: {self.question}")
        if self.amounts:
            parts.append("Amounts the person named (rupees): " + ", ".join(str(a) for a in self.amounts) + ".")
        if self.new_monthly_income is not None:
            parts.append(f"The new monthly income the person gave (rupees): {self.new_monthly_income}.")
        if self.fixed_rate_pct is not None:
            parts.append(f"A fixed rate the person wants priced (percent): {self.fixed_rate_pct}.")
        return " ".join(parts)


@dataclass(frozen=True)
class PricedOption:
    """One priced option, every field copied from an engine result."""

    source: str  # the tool that priced it
    loan_id: str | None
    name: str
    emi: str
    months: str
    end_date: str
    total_interest: str
    extra_cost: str = "0"
    affordability: str | None = None
    note: str = ""
    change_from_base: dict | None = None  # {"emi", "months", "total_interest"} for the standard scenarios


@dataclass
class ScenarioOutcome:
    status: str  # "ready", "needs_information" (stop and ask the person) or "handed_over"
    options: tuple[PricedOption, ...] = ()
    failed: tuple[tuple[str, str], ...] = ()  # (what, why): recorded and shown, never hidden
    needs: tuple[tuple[str, str], ...] = ()  # (what the person must give, why)
    assumptions: tuple[str, ...] = ()
    note: str = ""  # the agent's own words, only if every number in it came from a tool result
    note_problems: tuple[str, ...] = ()
    tool_results: tuple[dict, ...] = ()  # the engine's raw results, for the Planner and the Explainer
    handover: HandOver | None = None
    cost: Decimal = Decimal(0)

    @property
    def ready_for_planner(self) -> bool:
        return self.status == "ready" and bool(self.options)


# ---------------------------------------------------------------- the tools this agent may use, with the person's values enforced
def scenario_registry(svc: LoanPilotService, request: ScenarioRequest) -> ToolRegistry:
    """The tools on the Scenario role card, and nothing else, each checked against the request."""
    base = registry_for_agent("scenario", build_registry(svc))
    tools = []
    for name in base.names():
        tool = base._tools[name]
        props = tool.input_schema.get("properties", {})
        checks = []
        if "loan_id" in props:
            checks.append(lambda a: _own_loan(svc, request, a["loan_id"]))
        if "borrower_id" in props:
            checks.append(lambda a: _own_borrower(request, a["borrower_id"]))
        if name in ("replan_part_prepayment", "compare_prepay_vs_invest"):
            checks.append(lambda a: _given_amount(request, a["amount"]))
        if name == "replan_income_change":
            checks.append(lambda a: _given_income(request, a["new_monthly_income"]))
        if name == "replan_rate_change":
            checks.append(lambda a: _given_fixed_rate(request, a.get("fixed_rate_pct")))
        tools.append(replace(tool, fn=_guarded(tool.fn, checks)) if checks else tool)
    reg = ToolRegistry(tools)
    reg.service = svc
    return reg


def _guarded(fn, checks):
    def run(**args):
        for check in checks:
            check(args)
        return fn(**args)
    return run


def _own_loan(svc, request, loan_id):
    if svc.borrower_of(loan_id) != request.borrower_id:
        raise ToolError(f"{loan_id} is not a loan of borrower {request.borrower_id}; ask only about this borrower's loans")


def _own_borrower(request, borrower_id):
    if borrower_id != request.borrower_id:
        raise ToolError(f"ask only about borrower {request.borrower_id}")


def _same(a, b) -> bool:
    return Decimal(str(a)) == Decimal(str(b))


def _given_amount(request, amount):
    if not request.amounts:
        raise MissingInformation("the amount the person wants to prepay or invest", "The person has not named one. Ask them; never pick an amount.")
    if not any(_same(amount, a) for a in request.amounts):
        raise ToolError(f"{amount} is not an amount the person gave; use one of: {', '.join(str(a) for a in request.amounts)}")


def _given_income(request, income):
    if request.new_monthly_income is None:
        raise MissingInformation("the person's new monthly income", "The person has not given it. Ask them; never assume one.")
    if not _same(income, request.new_monthly_income):
        raise ToolError(f"{income} is not the income the person gave ({request.new_monthly_income})")


def _given_fixed_rate(request, rate):
    if rate is not None and (request.fixed_rate_pct is None or not _same(rate, request.fixed_rate_pct)):
        raise ToolError("a fixed rate can only be priced if the person gave it; leave fixed_rate_pct out")


# ---------------------------------------------------------------- the run
def scenario_runtime(client: LLMClient, svc: LoanPilotService, request: ScenarioRequest, log: RunLog, budget: Budget,
                     known: KnownPersonalData = KnownPersonalData(), *, model: str = MODEL_STRONG, **kw) -> AgentRuntime:
    return AgentRuntime(client, scenario_registry(svc, request), log, budget, known, model=model, **kw)


def run_scenario_agent(request: ScenarioRequest, svc: LoanPilotService, runtime: AgentRuntime, run_id: str) -> ScenarioOutcome:
    """Run the agent. Raises HandOverNeeded when it must stop; use `run_or_hand_over` to save a checkpoint too."""
    if request.loan_id:
        svc.loan_row(request.loan_id)
        _own_loan(svc, request, request.loan_id)
    svc.borrower_row(request.borrower_id)
    events: list[dict] = []
    previous = runtime.observer

    def watch(event: dict) -> None:
        events.append(event)
        if previous:
            previous(event)

    runtime.observer = watch
    try:
        result = runtime.run(run_id, SYSTEM, request.text(), agent="scenario")
    finally:
        runtime.observer = previous

    results = _distinct(result.tool_results)
    needs, failed = [], []
    for e in events:
        if e["kind"] != "tool_error":
            continue
        if e.get("needs"):
            item = (e["needs"], "I cannot price this without it. Please ask the person; it is never assumed, not even zero.")
            if item not in needs:
                needs.append(item)
        elif any(m in e["error"] for m in HAND_OVER_MARKERS):
            raise HandOverNeeded("a calculation could not be completed: " + e["error"], e["tool"], "a person must look at this loan")
        else:
            failed.append((e["tool"], e["error"]))

    options: list[PricedOption] = []
    for r in results:
        found, bad = _options_in(r["tool"], r["result"])
        options.extend(found)
        failed.extend(bad)
    if not options and not needs:
        raise HandOverNeeded("no option could be priced", "scenario", "a person must decide how to continue")

    note, problems = _check_note(result.text, results, request)
    return ScenarioOutcome(
        status="needs_information" if needs else "ready", options=tuple(options), failed=tuple(dict.fromkeys(failed)), needs=tuple(needs),
        assumptions=_assumptions(results), note=note, note_problems=problems, tool_results=tuple(results), cost=result.cost)


def run_or_hand_over(request: ScenarioRequest, svc: LoanPilotService, runtime: AgentRuntime, run_id: str, store: Store, log: RunLog,
                     known: KnownPersonalData = KnownPersonalData()) -> ScenarioOutcome:
    """Run; on any stop condition save a checkpoint and return a hand-over with a plain reason (skill 45)."""
    try:
        return run_scenario_agent(request, svc, runtime, run_id)
    except HandOverNeeded as err:
        h = hand_over(store, log, run_id, request.text(), {"done": [], "skill": "29-31 scenarios"}, err, known=known)
        return ScenarioOutcome(status="handed_over", handover=h)


def _distinct(results: list[dict]) -> list[dict]:
    seen, out = set(), []
    for r in results:
        key = (r["tool"], json.dumps(r["arguments"], sort_keys=True, default=str))
        if key not in seen:
            seen.add(key)
            out.append(r)
    return out


# ---------------------------------------------------------------- the options table, built from the engine's results
_OPTION_KEYS = {"name", "emi", "months", "total_interest", "end_date"}
_LOAN = re.compile(r"^LN\d+$")


def _options_in(tool: str, result: object) -> tuple[list[PricedOption], list[tuple[str, str]]]:
    """Every priced option inside one tool result, copied as is. A scenario row that failed is returned as a failure."""
    found: list[PricedOption] = []
    failed: list[tuple[str, str]] = []

    def option(d: dict, loan_id, change=None) -> PricedOption:
        return PricedOption(tool, loan_id, d["name"], d["emi"], str(d["months"]), d["end_date"], d["total_interest"], d.get("extra_cost", "0"),
                            d.get("affordability") or d.get("affordability_status"), d.get("note", ""), change)

    def walk(node, loan_id):
        if isinstance(node, dict):
            loan_id = node.get("loan_id", loan_id)
            row = node.get("result")
            if isinstance(row, dict) and _OPTION_KEYS <= row.keys():  # one row of the scenario table
                if row.get("error"):
                    failed.append((row["name"], row["error"]))
                else:
                    change = None if row["name"] == "base case" else {k: node[f"{k}_change"] for k in ("emi", "months", "interest") if f"{k}_change" in node}
                    found.append(option(row, loan_id, change))
            elif _OPTION_KEYS <= node.keys():  # one option
                found.append(option(node, loan_id))
            else:
                for k, v in node.items():
                    walk(v, k if _LOAN.match(str(k)) else loan_id)
        elif isinstance(node, list):
            if node and isinstance(node[0], str) and _LOAN.match(node[0]):
                loan_id = node[0]
            for v in node:
                walk(v, loan_id)

    walk(result, None)
    return found, failed


_ASSUMPTIONS = {
    "run_standard_scenarios": "Each benchmark scenario moves the benchmark by the stated points from today and holds it there; the EMI stays the same unless the minimum-EMI rule raises it. The income scenario changes affordability only.",
    "replan_rate_change": "Benchmarks stay at today's value after today; options are priced from the EMI period now running.",
    "replan_part_prepayment": "The prepayment is made right after the last EMI paid; the charge is the one the rules allow, plus 18% GST. Benchmarks stay at today's value.",
    "replan_income_change": "Benchmarks stay at today's value after today; the new income is the one the person gave.",
}


def _assumptions(results: list[dict]) -> tuple[str, ...]:
    out = []
    for r in results:
        if r["tool"] in _ASSUMPTIONS:
            out.append(_ASSUMPTIONS[r["tool"]])
        elif r["tool"] == "compare_prepay_vs_invest":
            x = r["result"]
            out.append(f"The investment return of {x['assumed_return_pct']}% ({x['return_basis']}) was given by the person, not chosen by LoanPilot; both paths are compared at the end of the loan as it stands.")
    return tuple(dict.fromkeys(out))


# ---------------------------------------------------------------- the note: no number that is in no tool result
def _check_note(text: str, results: list[dict], request: ScenarioRequest) -> tuple[str, tuple[str, ...]]:
    text = text.strip()
    if not text:
        return "", ()
    if len(text) > NOTE_LIMIT:
        return "", (f"the note is longer than {NOTE_LIMIT} characters, so it was removed",)
    money, percent, counts, dates = _figures(results, request)
    check = verify_numbers(text, money=money, percent=percent, counts=counts, dates=dates)
    if check.passed:
        return text, ()
    return "", tuple(f"the note was removed: {f.text!r} is not a figure from the engine" for f in check.unmatched)


def _dec(v) -> Decimal | None:
    if isinstance(v, bool):
        return None
    try:
        return Decimal(str(v))
    except InvalidOperation:
        return None


def _figures(results: list[dict], request: ScenarioRequest):
    """Every figure the engine returned (by kind, from its key), plus what the person gave. Numbers inside names and notes count for every kind."""
    from datetime import date
    money: set[Decimal] = set()
    percent: set[Decimal] = set()
    counts: set[Decimal] = set()
    dates: set = set()

    def loose(s: str):
        for m in re.findall(r"\d[\d,]*\.?\d*", s):
            d = _dec(m.replace(",", ""))
            if d is not None:
                money.add(d), percent.add(d), counts.add(d)

    def walk(node, key=""):
        if isinstance(node, dict):
            for k, v in node.items():
                walk(v, str(k))
        elif isinstance(node, list):
            for v in node:
                walk(v, key)
        elif isinstance(node, str):
            try:
                dates.add(date.fromisoformat(node))
                return
            except ValueError:
                pass
            d = _dec(node)
            if d is not None and re.fullmatch(r"-?\d+(\.\d+)?", node):
                (percent if "pct" in key else counts if "month" in key else money).add(d)
            else:
                loose(node)
        elif isinstance(node, (int, float)) and not isinstance(node, bool):
            d = _dec(node)
            (percent if "pct" in key else counts if "month" in key else money).add(d)

    for r in results:
        walk(r["result"])
        walk(r["arguments"])
    for a in request.amounts:
        money.add(a)
    for v in (request.new_monthly_income,):
        if v is not None:
            money.add(v)
    if request.fixed_rate_pct is not None:
        percent.add(request.fixed_rate_pct)
    counts |= {d.copy_abs() for d in counts}  # a change in months can be written without its sign
    money |= {d.copy_abs() for d in money}
    return money, percent, {int(c) for c in counts if c == c.to_integral_value()}, dates
