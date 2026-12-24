"""The Refinance Monitor (agent 2): an event or a question in, what changed and the engine's verdict out.

The AI reasons, code enforces (role card: Agents/refinance-monitor/role-card.md):
  * the AI chooses which tools to call to find out what changed and to gather the evidence for a loan;
  * the verdict (Switch, Stay, Negotiate or Wait) is DERIVED BY CODE from the engine's own results (verdict.py); the AI asks to record
    one and code accepts only the verdict the engine's checks give, and only once the evidence is in (grilling M2);
  * the lender's conversion fee is a value only the person can give: the tool refuses and the agent stops and asks, while the transfer answer
    is still shown, marked incomplete (M6, ADR 0001);
  * the AI asks only about the borrower's own loans, and only for the date window and the loan figures the request and the data give;
  * no AI words reach the outcome: every sentence is the engine's text or a fixed sentence (M7, D-044);
  * a tool the engine says a person must look at, the cost cap, or a case with no verdict ends in a hand-over with a saved checkpoint.
The Monitor never applies for or moves a loan; the person decides.
"""

import json
from dataclasses import dataclass, field, replace
from datetime import date
from decimal import Decimal

from ...agent import Budget, HandOver, HandOverNeeded, RunLog, hand_over
from ...engine_tools import build_registry
from ...llm import MODEL_STRONG, LLMClient
from ...missing import MissingInformation
from ...output_gates import OutputRefused, check_output
from ...role_cards import registry_for_agent
from ...runtime import AgentRuntime
from ...service import LoanPilotService
from ...store import KnownPersonalData, Store, _plain
from ...tools import Tool, ToolError, ToolRegistry
from ..common import EventTap, guarded, own_borrower, own_loan, same
from .verdict import ESTIMATE_NOTE, VERDICTS, Evidence, Verdict, derive

MONITOR_EVENTS = ("rate_change", "new_offer", "income_change", "bonus", "borrower_question")  # the events the route can send to the Monitor first (workflow/routing.py)
NEEDS_WINDOW = ("rate_change", "income_change", "bonus")  # events that are about what changed since a date
NEEDS_LOAN = ("new_offer", "borrower_question")  # events that ask for a verdict on one loan

SYSTEM = """You are the Refinance Monitor of LoanPilot. You find out what changed for a borrower, and for a refinance question you gather the evidence for one loan and record the verdict the engine's checks give. You never calculate, never apply for or move a loan, and never choose the verdict yourself: you ask to record one, and code accepts only the engine's.
How to work:
- For a rate change, call detect_benchmark_changes with the date given in the request, and get_next_reset for each of the borrower's loans it affects. For an income change or a bonus, call detect_life_events with the date given.
- For a refinance question about a loan, call, in any order: scan_better_offers and check_rules for that loan; check_same_lender_repricing if its rate is linked to the lender's MCLR (if it says it needs the fee, stop: the person must give it); and compare_loan_offers with exactly the values given in the request, so that a teaser offer is not missed.
- Then call record_verdict with the loan and the verdict. If it refuses, it tells you what is missing or what the engine's checks give.
- Never invent a date, a figure, a fee or an offer. If a tool refuses, leave it: it is recorded for the person.
- When you have recorded what the request needs, reply with the single word: done. Write nothing else: everything the person reads is built by code from the engine's results."""


@dataclass(frozen=True)
class MonitorRequest:
    event_type: str
    borrower_id: str
    loan_id: str | None = None  # the loan asked about (a new offer or a question)
    since: date | None = None  # the window an event is about (a rate change, an income change, a bonus)
    until: date | None = None
    question: str = ""
    saving_when_declined: Decimal | None = None  # the monthly saving when the person last declined an alert

    def __post_init__(self):
        if self.event_type not in MONITOR_EVENTS:
            raise ValueError(f"the Monitor handles {', '.join(MONITOR_EVENTS)}, not {self.event_type!r}")
        if self.event_type in NEEDS_WINDOW and self.since is None:
            raise ValueError(f"a {self.event_type} needs the date it is about (`since`)")
        if self.event_type in NEEDS_LOAN and not self.loan_id:
            raise ValueError(f"a {self.event_type} needs the loan it is about")

    def text(self) -> str:
        parts = [f"Event: {self.event_type}.", f"Borrower: {self.borrower_id}."]
        if self.loan_id:
            parts.append(f"Loan: {self.loan_id}.")
        if self.since:
            parts.append(f"Look at changes since {self.since.isoformat()}" + (f" until {self.until.isoformat()}." if self.until else "."))
        if self.question:
            parts.append(f"The person asks: {self.question}")
        return " ".join(parts)


@dataclass
class MonitorOutcome:
    status: str  # "ready", "needs_information" or "handed_over"
    what_changed: tuple[str, ...] = ()
    affected_loans: tuple[str, ...] = ()  # the borrower's open loans the changes reach
    resets: tuple[str, ...] = ()  # when each affected loan next resets, and to what
    verdicts: tuple[Verdict, ...] = ()
    needs: tuple[tuple[str, str], ...] = ()
    failed: tuple[tuple[str, str], ...] = ()
    alert: bool | None = None  # should_raise_refinance_alert, when it was asked
    estimate: str = ESTIMATE_NOTE
    tool_results: tuple[dict, ...] = ()
    handover: HandOver | None = None
    cost: Decimal = Decimal(0)


# ---------------------------------------------------------------- the session
@dataclass
class MonitorSession:
    request: MonitorRequest
    svc: LoanPilotService
    runtime: AgentRuntime
    _live: list[dict] = field(default_factory=list)  # every engine result as it arrives, so a verdict is checked against the evidence really fetched
    verdicts: dict[str, Verdict] = field(default_factory=dict)
    fee_asked: set[str] = field(default_factory=set)  # loans whose conversion fee the tool asked the person for
    pool: list[dict] = field(default_factory=list)  # the distinct engine results, set when the run ends (handed on to the Planner and the Explainer)
    _ran: bool = False

    # ------------------------------------------------------------ the run
    def run(self, run_id: str) -> MonitorOutcome:
        """Run the Monitor. Raises HandOverNeeded when it must stop; use `run_or_hand_over` to save a checkpoint too."""
        if self._ran:
            raise ValueError("a Monitor session runs once; start a new one")
        self._ran = True
        req = self.request
        with EventTap(self.runtime) as tap:
            text = req.text()
            if req.event_type in NEEDS_LOAN:  # the engine's own values: the tools show other month counts too (as rates stand, or in the records)
                text += f" For compare_loan_offers use exactly: {_exact(self.svc, req.loan_id)}."
            result = self.runtime.run(run_id, SYSTEM, text, agent="refinance-monitor")
        needs, failed = tap.sort_errors()
        failed = [f for f in failed if f[0] != "record_verdict"]  # the AI's own refused attempts are not the person's business
        self.pool = _distinct(self._live)

        changes = [r for r in self.pool if r["tool"] == "detect_benchmark_changes"]
        events = [r for r in self.pool if r["tool"] == "detect_life_events"]
        if req.event_type == "rate_change" and not changes:
            raise HandOverNeeded("the Monitor did not look up what changed in the rates", "monitor", "a person must decide how to continue")
        if req.event_type in ("income_change", "bonus") and not events:
            raise HandOverNeeded("the Monitor did not look up what changed for the borrower", "monitor", "a person must decide how to continue")
        if req.event_type in NEEDS_LOAN and req.loan_id not in self.verdicts:
            raise HandOverNeeded(f"the Monitor did not give a verdict for {req.loan_id}", "monitor", "a person must decide how to continue")

        what, affected = self._what_changed(changes, events)
        resets = tuple(f"{r['result']['loan_id']}: the rate is {r['result']['reset']['current_rate_pct']}% now; it resets next on {r['result']['reset']['next_reset']} to "
                       f"{r['result']['reset']['next_rate_pct']}% (benchmarks held at today's value)." for r in self.pool if r["tool"] == "get_next_reset")
        alerts = [r["result"]["raise_alert"] for r in self.pool if r["tool"] == "should_raise_refinance_alert"][:1]  # the first answer stands
        verdicts = tuple(self.verdicts[l] for l in sorted(self.verdicts))
        return MonitorOutcome("needs_information" if needs else "ready", what, affected, resets, verdicts, tuple(needs), tuple(dict.fromkeys(failed)),
                              alerts[0] if alerts else None, tool_results=tuple(self.pool), cost=result.cost)

    def run_or_hand_over(self, run_id: str, store: Store, log: RunLog, known: KnownPersonalData | None = None) -> MonitorOutcome:
        """Run; on any stop condition save a checkpoint (with the verdicts so far) and return a hand-over with a plain reason (skill 45)."""
        try:
            return self.run(run_id)
        except HandOverNeeded as err:
            state = {"done": sorted(self.verdicts), "verdicts": {l: v.verdict for l, v in self.verdicts.items()}, "skill": "36 recommend-refinance-decision"}
            h = hand_over(store, log, run_id, self.request.question or f"look into a {self.request.event_type}", state, err, known=known or self.runtime.known)
            return MonitorOutcome("handed_over", handover=h)

    # ------------------------------------------------------------ what changed, in the engine's own words
    def _what_changed(self, changes: list[dict], events: list[dict]) -> tuple[tuple[str, ...], tuple[str, ...]]:
        lines: list[str] = []
        affected: set[str] = set()
        mine = {l: r for l, r in self.svc.loans.items() if r["borrower_id"] == self.request.borrower_id and Decimal(r["outstanding_principal_inr"]) > 0}
        for r in changes:
            res = r["result"]
            for c in res["changes"]:
                if c.get("from_news"):  # a market move from verified news, applied by the engine from today (the news search engine)
                    label = {"repo": "repo rate", "mclr": "MCLR of every lender"}.get(c["benchmark_type"], "reference rate of every lender")
                    lines.append(f"Verified news moves the {label} by {c['change_pct']} points from {c['effective_date']} (source: {c['source_url']}); "
                                 f"it reaches {c['loans_affected']} open loans.")
                else:
                    label = {"repo": "repo rate", "mclr": f"MCLR of lender {c['lender_id']}"}.get(c["benchmark_type"], f"reference rate of lender {c['lender_id']}")
                    lines.append(f"The {label} changed from {c['old_pct']}% to {c['new_pct']}% on {c['effective_date']}; it reaches {c['loans_affected']} open loans.")
                for l, row in mine.items():
                    if row["rate_type"] == "floating" and row["benchmark_type"] == c["benchmark_type"] and (c["lender_id"] is None or row["lender_id"] == c["lender_id"]):
                        affected.add(l)
            if res["truncated"]:
                lines.append(f"Only the latest {len(res['changes'])} of {res['total_changes']} changes are listed.")
            if not res["changes"]:
                lines.append(f"No benchmark changed between {res['since']} and {res['until']}.")
        for r in events:
            until = self.request.until.isoformat() if self.request.until else None
            kept = [e for e in r["result"]["events"] if until is None or e["event_date"] <= until]
            for e in kept:
                what = {"bonus": f"a bonus of ₹{e['amount']}"}.get(e["event_type"]) or (
                    f"the monthly income changed to ₹{e['new_monthly_income']}" if e.get("new_monthly_income") else
                    f"{e['event_type'].replace('_', ' ')}" + (f" of ₹{e['amount']}" if e.get("amount") else "") + (f" on {e['loan_id']}" if e.get("loan_id") else ""))
                lines.append(f"On {e['event_date']}: {what}.")
            if not kept:
                lines.append("No income change, bonus or prepayment was recorded in that window.")
        return tuple(lines), tuple(sorted(affected))

    # ------------------------------------------------------------ the recording tool (enforces the engine's verdict)
    def _own(self, tool: str, loan_id: str) -> dict | None:
        for r in reversed(self._live):
            if r["tool"] == tool and r["arguments"].get("loan_id") == loan_id:
                return r["result"]
        return None

    def _record(self, loan_id: str, verdict: str) -> dict:
        req = self.request
        if req.event_type not in NEEDS_LOAN or loan_id != req.loan_id:
            raise ToolError(f"a verdict is asked only for the loan in the request ({req.loan_id or 'none for this event'})")
        if loan_id in self.verdicts:
            raise ToolError(f"{loan_id} already has a verdict")
        scan = self._own("scan_better_offers", loan_id)
        rules = self._own("check_rules", loan_id)
        missing = [t for t, got in (("scan_better_offers", scan), ("check_rules", rules)) if got is None]
        if missing:
            raise ToolError(f"call {' and '.join(missing)} for {loan_id} first: the verdict comes from the engine's checks")
        is_mclr = self.svc.loan_row(loan_id)["benchmark_type"] == "mclr"
        repricing = self._own("check_same_lender_repricing", loan_id) if is_mclr else None
        fee_missing = is_mclr and repricing is None
        if fee_missing and loan_id not in self.fee_asked:
            raise ToolError(f"{loan_id} is priced on the lender's MCLR: call check_same_lender_repricing first. If it says it needs the fee, stop: record the verdict again afterwards and the person will be asked")
        comparison = self._comparison(loan_id)
        if comparison is None and scan["scan"]["checked"] > 0 and not scan["scan"]["candidates"]:
            raise ToolError("offers were checked and none passes: call compare_loan_offers with exactly " + _exact(self.svc, loan_id) + ", so that a teaser offer is not missed")
        derived = derive(loan_id, Evidence(scan, rules, self.svc.as_of, repricing, fee_missing, comparison))
        if verdict != derived.verdict:
            raise ToolError(f"the engine's checks give {derived.verdict} for {loan_id}, not {verdict}: {' '.join(derived.reasons)}")
        self.verdicts[loan_id] = derived
        return {"recorded": loan_id, "verdict": derived.verdict, "incomplete": derived.incomplete}

    def _comparison(self, loan_id: str) -> list | None:
        facts = _facts(self.svc, loan_id)
        for r in reversed(self._live):
            a = r["arguments"]
            if r["tool"] == "compare_loan_offers" and a.get("balance_transfer") is True and same(a["amount"], facts["amount"]) and a["months"] == facts["months"] \
                    and a["loan_type"] == facts["loan_type"] and a["credit_score"] == facts["credit_score"]:
                return r["result"]["ranked"]
        return None


def _distinct(results: list[dict]) -> list[dict]:
    seen, out = set(), []
    for r in results:
        key = (r["tool"], json.dumps(r["arguments"], sort_keys=True, default=str))
        if key not in seen:
            seen.add(key)
            out.append(r)
    return out


def _facts(svc: LoanPilotService, loan_id: str) -> dict:
    pos = svc.position(loan_id)
    return {"amount": pos.balance, "months": pos.original_tenure_months - pos.emis_paid, "loan_type": pos.loan_type,
            "credit_score": int(svc.borrower_row(svc.borrower_of(loan_id))["credit_score"])}


def _exact(svc: LoanPilotService, loan_id: str) -> str:
    """The only arguments compare_loan_offers accepts for this loan, in words the AI can copy. `months` is what is left of the contract's term."""
    f = _facts(svc, loan_id)
    return f"amount {f['amount']}, months {f['months']}, loan_type {f['loan_type']}, credit_score {f['credit_score']}, balance_transfer true"


# ---------------------------------------------------------------- the tools this agent may use
def monitor_registry(svc: LoanPilotService, request: MonitorRequest, session: MonitorSession) -> ToolRegistry:
    """The tools on the Monitor role card and nothing else, each checked against the request."""
    base = registry_for_agent("refinance-monitor", build_registry(svc))
    tools = []
    for name in base.names():
        tool = base._tools[name]
        props = tool.input_schema.get("properties", {})
        checks = []
        if "loan_id" in props:
            checks.append(lambda a: own_loan(svc, request, a["loan_id"]))
        if "borrower_id" in props:
            checks.append(lambda a: own_borrower(request, a["borrower_id"]))
        if name == "detect_benchmark_changes":
            checks.append(lambda a: _window(request, a.get("since"), a.get("until")))
            checks.append(lambda a: _no_limit(a.get("limit")))
        if name == "detect_life_events":
            checks.append(lambda a: _window(request, a.get("since"), request.until.isoformat() if request.until else None))
        if name == "check_same_lender_repricing":
            checks.append(lambda a: _repricing_loan(svc, request, a["loan_id"]))
        if name == "compare_loan_offers":
            checks.append(lambda a: _own_loan_facts(svc, request, a))
        if name == "should_raise_refinance_alert":
            checks.append(lambda a: _alert_figures(request, session, a))
        fn = guarded(tool.fn, checks) if checks else tool.fn
        if name == "check_same_lender_repricing":
            fn = _noting_fee(fn, session)
        tools.append(replace(tool, fn=_logging(fn, name, session)))
    reg = ToolRegistry(tools)
    schema = {"type": "object", "properties": {"loan_id": {"type": "string"}, "verdict": {"type": "string", "enum": list(VERDICTS)}},
              "required": ["loan_id", "verdict"], "additionalProperties": False}
    reg.register(Tool("record_verdict", "Record the verdict for the loan in the request. Only the verdict the engine's checks give is accepted, and only once the evidence is in.", schema,
                      session._record, "36 recommend-refinance-decision", returns="whether the verdict was recorded.", effect="run_state"))
    reg.service = svc
    return reg


def _logging(fn, name, session):
    """Keep each engine result as it arrives, so the verdict can be checked against the evidence the AI really fetched."""
    def run(**args):
        out = fn(**args)
        plain = _plain(out)
        try:
            check_output(name, plain)  # a result the output gate refuses is never evidence (the registry would refuse it too, but only after this)
        except OutputRefused as exc:
            raise ToolError(str(exc)) from exc
        session._live.append({"tool": name, "arguments": args, "result": plain})
        return out
    return run


def _noting_fee(fn, session):
    def run(**args):
        try:
            return fn(**args)
        except MissingInformation:  # the person has not given the fee: remember that it was asked, so the verdict can be recorded as incomplete
            session.fee_asked.add(args["loan_id"])
            raise
    return run


def _window(request: MonitorRequest, since, until):
    if request.since is None:
        raise ToolError("this event is not about a date window; leave detect_benchmark_changes and detect_life_events alone")
    if since != request.since.isoformat():
        raise ToolError(f"look at changes since {request.since.isoformat()}, the date in the request")
    want = request.until.isoformat() if request.until else None
    if until != want:
        raise ToolError(f"use until {want}, the date in the request" if want else "leave `until` out; the window ends today")


def _no_limit(limit):
    if limit is not None:
        raise ToolError("leave `limit` out: every change in the window is listed, not a number you choose")


def _repricing_loan(svc, request, loan_id):
    """Asking the current lender to reprice is for the loan in the request, and only if its rate is linked to the lender's MCLR."""
    if loan_id != request.loan_id:
        raise ToolError(f"the same-lender check is for the loan in the request ({request.loan_id or 'none for this event'})")
    if svc.loan_row(loan_id)["benchmark_type"] != "mclr":
        raise ToolError(f"{loan_id} is not priced on the lender's MCLR, so there is nothing to reprice")


def _own_loan_facts(svc, request, args):
    """compare_loan_offers must describe one of the borrower's own open loans, as a balance transfer."""
    if args.get("balance_transfer") is not True:
        raise ToolError("compare the offers as a balance transfer (balance_transfer true)")
    for loan_id in svc.positions_of(request.borrower_id):
        f = _facts(svc, loan_id)
        if same(args["amount"], f["amount"]) and args["months"] == f["months"] and args["loan_type"] == f["loan_type"] and args["credit_score"] == f["credit_score"]:
            return
    mine = [request.loan_id] if request.loan_id else sorted(svc.positions_of(request.borrower_id))
    raise ToolError("the figures come from the data, not from you. Use exactly: " + "; or ".join(f"for {l}: {_exact(svc, l)}" for l in mine))


def _alert_figures(request, session, args):
    seen = {Decimal(r["result"]["scan"]["candidates"][0]["break_even"]["first_month_saving"]) for r in session._live
            if r["tool"] == "scan_better_offers" and r["result"]["scan"]["candidates"]}
    if not any(same(args["monthly_saving_now"], s) for s in seen):
        raise ToolError("monthly_saving_now must be the first-month saving the offer scan returned")
    declined = args.get("saving_when_declined")
    if request.saving_when_declined is None:
        if declined is not None:
            raise ToolError("the person has not declined an alert before: leave saving_when_declined out")
    elif declined is None or not same(declined, request.saving_when_declined):
        raise ToolError(f"the person declined an alert at {request.saving_when_declined}: give exactly that as saving_when_declined")


def start_monitor(client: LLMClient, svc: LoanPilotService, request: MonitorRequest, log: RunLog, budget: Budget,
                  known: KnownPersonalData = KnownPersonalData(), *, model: str = MODEL_STRONG, **kw) -> MonitorSession:
    """Build the Monitor's runtime and session."""
    svc.borrower_row(request.borrower_id)
    if request.loan_id:
        svc.loan_row(request.loan_id)
        own_loan(svc, request, request.loan_id)
    session = MonitorSession(request, svc, None)  # type: ignore[arg-type]
    session.runtime = AgentRuntime(client, monitor_registry(svc, request, session), log, budget, known, model=model, **kw)
    return session
