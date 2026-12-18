"""The Scenario agent (agent 3): an event comes in, priced "what if" options come out.

The AI reasons, code enforces (role card: Agents/scenario/role-card.md):
  * the AI chooses WHICH scenarios the event needs and calls the engine's tools; it never calculates;
  * the options table is built by code from the tools' own results, so every figure equals the engine's;
  * a value only the person can give (the investment return, a bonus amount, a new income, a fixed rate) is
    never chosen by the AI: the tool refuses and the agent stops and asks (ADR 0001);
  * the AI may only ask about the borrower in the request, and only with the numbers the person gave;
  * a scenario that fails is recorded and shown, never hidden; a failed base case, an EMI too low to repay the loan,
    or the cost cap ends in a hand-over;
  * everything the person asked for is priced, or refused with a reason, or the run ends: nothing they gave is silently left out;
  * the AI writes no text of its own into the outcome: the table, the failures and the assumptions are all built by code.
The agent never chooses the best option: that is the Planner's job.
"""

import json
import re
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal

from ...agent import Budget, HandOver, HandOverNeeded, RunLog, hand_over
from ...engine_tools import build_registry
from ...llm import MODEL_STRONG, LLMClient
from ...missing import MissingInformation  # noqa: F401  (kept for callers that catch it)
from ...role_cards import registry_for_agent
from ...runtime import AgentRuntime
from ...service import LoanPilotService
from ...store import KnownPersonalData, Store
from ...tools import ToolError, ToolRegistry
from ..common import EventTap, given_amount, guarded, own_borrower, own_loan, same

SCENARIO_EVENTS = ("rate_change", "income_change", "bonus", "borrower_question")  # the events the route can send to Scenario (workflow/routing.py)

SYSTEM = """You are the Scenario agent of LoanPilot. When something changes in a borrower's life or loan, you choose which "what if" options are needed and have the calculation engine price each one with your tools. You never calculate, never choose the best option (the Planner does that) and never recommend.
How to work:
- Pick only the scenarios the event needs: a rate change needs the rate options and the standard scenario set for a floating loan; an income change needs the income tool; a bonus or a prepayment question needs the prepayment tool and, if the person wants it, the prepay-or-invest comparison. Do not run tools the event does not need.
- Price everything the person named: each amount, a new income, a fixed rate, and each change they asked to try (run_custom_scenario, with exactly the numbers they gave).
- Use only the amounts, income, fixed rate and changes the person gave in the request. Never invent one, and never set an end date yourself. If a tool says it needs something from the person, stop calling tools.
- If a tool refuses or a scenario fails, leave it: it is recorded for the person. Do not work around it.
- When everything is priced, reply with the single word: done. Write nothing else: the table, the assumptions and the failures are built by code from your tool results."""


@dataclass(frozen=True)
class WhatIf:
    """One change the person asked to try. Every number is theirs, never the AI's; at least one of the four changes must be set."""

    benchmark_shift_pct: Decimal | None = None  # points up or down, on a floating loan
    from_date: date | None = None  # when the benchmark move starts (default: today)
    emi_change_pct: Decimal | None = None
    emi_change_inr: Decimal | None = None  # rupees more or less each month
    income_change_pct: Decimal | None = None

    def __post_init__(self):
        if all(v is None for v in (self.benchmark_shift_pct, self.emi_change_pct, self.emi_change_inr, self.income_change_pct)):
            raise ValueError("a what-if must change something: a benchmark move, an EMI change or an income change")
        if self.from_date is not None and self.benchmark_shift_pct is None:
            raise ValueError("a date only goes with a benchmark move")

    def text(self) -> str:
        bits = []
        if self.benchmark_shift_pct is not None:
            bits.append(f"the benchmark moves {self.benchmark_shift_pct:+} points" + (f" from {self.from_date.isoformat()}" if self.from_date else ""))
        if self.emi_change_pct is not None:
            bits.append(f"the EMI changes {self.emi_change_pct:+}%")
        if self.emi_change_inr is not None:
            bits.append(f"the EMI changes by {self.emi_change_inr:+} rupees")
        if self.income_change_pct is not None:
            bits.append(f"income changes {self.income_change_pct:+}%")
        return " and ".join(bits)

    def matches(self, args: dict) -> bool:
        """Does a tool call carry exactly this change, nothing more, nothing less?"""
        def eq(a, b):
            return (a is None and b is None) or (a is not None and b is not None and same(a, b))
        d = args.get("from_date")
        return (eq(args.get("benchmark_shift_pct"), self.benchmark_shift_pct) and eq(args.get("emi_change_pct"), self.emi_change_pct)
                and eq(args.get("emi_change_inr"), self.emi_change_inr) and eq(args.get("income_change_pct"), self.income_change_pct)
                and (d is None) == (self.from_date is None) and (d is None or date.fromisoformat(d) == self.from_date))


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
    what_ifs: tuple[WhatIf, ...] = ()  # changes the person asked to try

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
        for w in self.what_ifs:
            parts.append(f"The person asks what happens if {w.text()}.")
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
    warnings: tuple[str, ...] = ()  # things the person should know that did not stop the run (an EMI the rules require to be raised)
    tool_results: tuple[dict, ...] = ()  # the engine's raw results, for the Planner and the Explainer
    handover: HandOver | None = None
    cost: Decimal = Decimal(0)

    @property
    def ready_for_planner(self) -> bool:
        return self.status == "ready" and bool(self.options)

    @property
    def comparisons(self) -> tuple[dict, ...]:
        """The prepay-or-invest comparisons (they are not rows of the options table), exactly as the engine gave them."""
        return tuple(r["result"] for r in self.tool_results if r["tool"] == "compare_prepay_vs_invest")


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
            checks.append(lambda a: own_loan(svc, request, a["loan_id"]))
        if "borrower_id" in props:
            checks.append(lambda a: own_borrower(request, a["borrower_id"]))
        if name in ("replan_part_prepayment", "compare_prepay_vs_invest"):
            checks.append(lambda a: given_amount(request, a["amount"]))
        if name == "replan_income_change":
            checks.append(lambda a: _given_income(request, a["new_monthly_income"]))
        if name == "replan_rate_change":
            checks.append(lambda a: _given_fixed_rate(request, a.get("fixed_rate_pct")))
            checks.append(lambda a: _no_target(a.get("target_months")))
        if name == "run_custom_scenario":
            checks.append(lambda a: _given_what_if(request, a))
        tools.append(replace(tool, fn=guarded(tool.fn, checks)) if checks else tool)
    reg = ToolRegistry(tools)
    reg.service = svc
    return reg


def _given_income(request, income):
    if request.new_monthly_income is None:
        raise MissingInformation("the person's new monthly income", "The person has not given it. Ask them; never assume one.")
    if not same(income, request.new_monthly_income):
        raise ToolError(f"{income} is not the income the person gave ({request.new_monthly_income})")


def _no_target(target_months):
    if target_months is not None:
        raise ToolError("the end date to aim for is the loan's own and cannot be chosen here; leave target_months out")


def _given_what_if(request, args):
    if not request.what_ifs:
        raise MissingInformation("the change the person wants to try (a benchmark move, an EMI change or an income change)", "The person has not named one. Ask them; never try numbers of your own.")
    if not any(w.matches(args) for w in request.what_ifs):
        raise ToolError("that is not a change the person gave; the changes they gave are: " + "; ".join(w.text() for w in request.what_ifs))


def _given_fixed_rate(request, rate):
    if rate is not None and (request.fixed_rate_pct is None or not same(rate, request.fixed_rate_pct)):
        raise ToolError("a fixed rate can only be priced if the person gave it; leave fixed_rate_pct out")


# ---------------------------------------------------------------- the run
def scenario_runtime(client: LLMClient, svc: LoanPilotService, request: ScenarioRequest, log: RunLog, budget: Budget,
                     known: KnownPersonalData = KnownPersonalData(), *, model: str = MODEL_STRONG, **kw) -> AgentRuntime:
    return AgentRuntime(client, scenario_registry(svc, request), log, budget, known, model=model, **kw)


def run_scenario_agent(request: ScenarioRequest, svc: LoanPilotService, runtime: AgentRuntime, run_id: str) -> ScenarioOutcome:
    """Run the agent. Raises HandOverNeeded when it must stop; use `run_or_hand_over` to save a checkpoint too."""
    if request.loan_id:
        svc.loan_row(request.loan_id)
        own_loan(svc, request, request.loan_id)
    svc.borrower_row(request.borrower_id)
    with EventTap(runtime) as tap:
        result = runtime.run(run_id, SYSTEM, request.text(), agent="scenario")
    results = _distinct(result.tool_results)
    needs, failed = tap.sort_errors()
    refused = [e for e in tap.events if e["kind"] == "tool_error"]

    options: list[PricedOption] = []
    for r in results:
        found, bad = _options_in(r["tool"], r["result"])
        options.extend(found)
        failed.extend(bad)
    missing_return = _missing_return(request, svc, results, refused)
    if missing_return and all(n[0] != missing_return[0] for n in needs):
        needs.append(missing_return)
    if not needs:
        unpriced = _unpriced(request, results, refused)
        if unpriced:
            raise HandOverNeeded("the Scenario agent did not price what the person asked: " + "; ".join(unpriced), "scenario", "a person must decide how to continue")
    if not options and not needs:
        raise HandOverNeeded("no option could be priced", "scenario", "a person must decide how to continue")
    return ScenarioOutcome(
        status="needs_information" if needs else "ready", options=tuple(options), failed=tuple(dict.fromkeys(failed)), needs=tuple(needs),
        assumptions=_assumptions(results), warnings=_warnings(results), tool_results=tuple(results), cost=result.cost)


def _tried(tool: str, pred, results: list[dict], refused: list[dict]) -> bool:
    """Was this call priced, or refused with a reason the person will see? Either way it is accounted for."""
    return any(r["tool"] == tool and pred(r["arguments"]) for r in results) or any(e["tool"] == tool and pred(e.get("arguments") or {}) for e in refused)


def _unpriced(request: ScenarioRequest, results: list[dict], refused: list[dict]) -> list[str]:
    """What the person gave that was neither priced nor refused: it must never be silently left out."""
    out = []
    for a in request.amounts:
        if not _tried("replan_part_prepayment", lambda x, a=a: "amount" in x and same(x["amount"], a), results, refused):
            out.append(f"what to do with ₹{a}")
        if request.event_type == "bonus" and not _tried("compare_prepay_vs_invest", lambda x, a=a: "amount" in x and same(x["amount"], a), results, refused):
            out.append(f"prepay or invest ₹{a}")
    if request.new_monthly_income is not None and not _tried("replan_income_change", lambda x: "new_monthly_income" in x and same(x["new_monthly_income"], request.new_monthly_income), results, refused):
        out.append(f"an income of ₹{request.new_monthly_income}")
    if request.fixed_rate_pct is not None and not _tried("replan_rate_change", lambda x: x.get("fixed_rate_pct") is not None and same(x["fixed_rate_pct"], request.fixed_rate_pct), results, refused):
        out.append(f"a fixed rate of {request.fixed_rate_pct}%")
    for w in request.what_ifs:
        if not _tried("run_custom_scenario", w.matches, results, refused):
            out.append(f"what if {w.text()}")
    return out


RETURN_NEEDED = ("the return you expect from investing, and whether it is before or after tax",
                 "I cannot compare prepaying with investing without it. Please ask the person; it is never assumed, not even zero.")


def _missing_return(request: ScenarioRequest, svc: LoanPilotService, results: list[dict], refused: list[dict]):
    """A bonus is a prepay-or-invest question. If the person has not given their expected return, the agent must stop and ask,
    whether or not the AI remembered to try the comparison."""
    if request.event_type != "bonus" or not request.amounts:
        return None
    if any(r["tool"] == "compare_prepay_vs_invest" for r in results):
        return None
    return RETURN_NEEDED if svc.person_facts.get(("investment_return", request.borrower_id)) is None else None


def _warnings(results: list[dict]) -> tuple[str, ...]:
    out = []
    for r in results:
        if r["tool"] == "get_minimum_emi" and r["result"].get("must_raise"):
            x = r["result"]
            out.append(f"{x['loan_id']}: the EMI of ₹{x['current_emi']} is below the ₹{x['minimum_emi']} that repays the loan within its maximum tenure; the rules require it to be raised (D-017).")
    return tuple(out)


def run_or_hand_over(request: ScenarioRequest, svc: LoanPilotService, runtime: AgentRuntime, run_id: str, store: Store, log: RunLog,
                     known: KnownPersonalData | None = None) -> ScenarioOutcome:
    """Run; on any stop condition save a checkpoint and return a hand-over with a plain reason (skill 45).
    The personal data masked is the runtime's own, unless the caller gives another."""
    try:
        return run_scenario_agent(request, svc, runtime, run_id)
    except HandOverNeeded as err:
        h = hand_over(store, log, run_id, request.text(), {"done": [], "skill": "29-31 scenarios"}, err, known=known or runtime.known)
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


options_in = _options_in  # public name: the Planner groups the Scenario agent's tool results into decisions with it
