"""The orchestrator: one event goes in, one proposal comes out for a person to decide (plan items 5.1 to 5.4).

It runs the agents as one case along a route that code enforces (D-039, D-048):

    rate_change        Monitor, Scenario, Planner, Explainer, number check, the person
    income_change      Scenario, Planner, Explainer, number check, the person
    bonus              Scenario, Planner, Explainer, number check, the person
    new_offer          Monitor, Explainer, number check, the person
    borrower_question  topic "refinance": Monitor, Explainer, number check, the person
                       topic "loan_order": Planner, Explainer, number check, the person

The route is fixed per event; the only choice an agent makes is the Planner's own (explain, ask for more options, hand over).
The orchestrator never calculates and never writes a figure: every number comes from an agent's outcome, which comes from the engine.

What it guarantees, in code:
  * the case moves only through the state machine in `cases.py`; only a person can approve, change or reject (`decide`);
  * a proposal reaches the person only after the Explainer and an independent number check have passed;
  * every failure ends in a hand-over with a saved checkpoint, never a guess and never a crash; a value only the person can
    give (the repricing fee, the expected return, an amount) is asked for in the hand-over, never assumed (ADR 0001);
  * if the process is killed in the middle, `recover` hands the case over and `resume` runs the analysis again from the start
    (the engine's figures are the same every time; what an AI writes may differ, and passes the same checks again);
  * if the live AI's requests for today run out, the case is **paused**, never moved to another model (D-066): every AI answer of the run
    is saved in a checkpoint, and `continue_paused` (called by the backend when the limit resets) replays them, so the agents reach the
    point where the case stopped without asking the AI again, then go on with the live AI (`replay.py`);
  * the person's decision is recorded (skill 42) and an approved plan is saved as the new baseline (skill 43);
  * nothing here can move money, apply for, sign or switch a loan.
"""

import json
import threading
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from typing import Callable

from ..agent import Budget, HandOverNeeded, RunLog, hand_over
from ..agents.explainer.explainer import ExplainerSession, number_check, start_explainer
from ..agents.planner.planner import PlannerOutcome, PlannerRequest, start_planner
from ..agents.refinance_monitor.monitor import MonitorOutcome, MonitorRequest, start_monitor
from ..agents.refinance_monitor.verdict import FEE_NEEDED, STAY
from ..agents.scenario.scenario import RETURN_NEEDED, ScenarioOutcome, ScenarioRequest, run_or_hand_over as run_scenario, scenario_runtime
from ..dataset.config import DATASET_VERSION
from ..engine.market_move import MarketMove
from ..guards import screen_input
from ..llm import AIDailyLimit, LLMClient, Pricing
from ..privacy import mask_structure
from ..service import LoanPilotService
from ..store import Decision, KnownPersonalData, PersonalDataError, _plain
from . import routing as R
from .cases import ANALYSING, HANDED_OVER, NEW, PAUSED, WAITING, Case, CaseError, Proposal
from .replay import RecordingClient
from .sqlite_store import SqliteStore

ENGINE_VERSION = "0.1.0"
MAX_DETAIL = 5_000  # characters of an event's details given from outside: far more than any screen sends
MAX_AMOUNT = Decimal(10) ** 12  # rupees; a larger amount is a slip or an attack, so it is asked for again
SYSTEM_DETAIL = ("news_move", "news")  # written by the news engine after its own checks (public news); the backend refuses them from outside
AMOUNT_DETAIL = ("amount", "new_monthly_income")
TOPIC_ASK = "what the question is about: 'refinance' (should I switch?) or 'loan_order' (which loan first?)"


class UnsupportedEvent(CaseError):
    """The event cannot be run by the orchestrator (an unknown type, or a letter, which has its own confirmation flow)."""


@dataclass(frozen=True)
class Event:
    event_type: str
    borrower_id: str
    loan_id: str | None = None
    detail: dict = field(default_factory=dict)


class _Stop(Exception):
    """A step cannot go on: the case is handed to a person (never a guess)."""

    def __init__(self, reason: str, failed: str = "", needed: str = "", checkpoint_id: str | None = None, extra: dict | None = None, needs: list | None = None):
        super().__init__(reason)
        self.reason, self.failed, self.needed, self.checkpoint_id, self.extra = reason, failed, needed, checkpoint_id, extra or {}
        self.needs = needs or []  # what only a person can give, as data: [{"kind", "what", "why"}] (the screens show the right form for each kind)


@dataclass
class _Run:
    """Everything one analysis needs, so each step is a small function."""

    case: Case
    run_id: str
    route: R.Route
    client: LLMClient
    budget: Budget
    log: RunLog
    observer_for: Callable[[str], Callable[[dict], None]]
    done: list[str] = field(default_factory=list)
    monitor: MonitorOutcome | None = None
    scenario: ScenarioOutcome | None = None
    planner: PlannerOutcome | None = None
    extra: dict = field(default_factory=dict)
    svc: LoanPilotService | None = None  # the service the agents use: the shared one, or a copy carrying a move from verified news


class Orchestrator:
    def __init__(self, svc: LoanPilotService, store: SqliteStore, client_factory: Callable[[], LLMClient], log: RunLog, *,
                 cap_per_run: Decimal = Decimal(50), cap_per_day: Decimal = Decimal(500), known: KnownPersonalData = KnownPersonalData(),
                 observer: Callable[[dict], None] | None = None, model: str | None = None, pricing: Pricing | None = None,
                 usage_probe: Callable[[], dict] | None = None,
                 svc_for: Callable[[str], LoanPilotService] | None = None):
        self.svc, self.store, self.client_factory, self.log, self.known = svc, store, client_factory, log, known
        self.cap_per_run, self.cap_per_day, self.observer = cap_per_run, cap_per_day, observer
        self.model_kw = ({"model": model} if model else {}) | ({"pricing": pricing} if pricing else {})
        self.svc_for = svc_for or (lambda borrower_id: svc)  # a person's own loan is answered by their own copy of the service (own_loans.py)
        self.usage_probe = usage_probe  # the live AI's requests used today (Gemini's free tier), shown with the cost (D-061)
        self._lock = threading.RLock()
        self._running: set[str] = set()

    # ================================================================ the public flow
    def create(self, event: Event) -> Case:
        """Open a case for the event. Nothing runs yet."""
        if event.event_type == "letter_uploaded":
            raise UnsupportedEvent("a letter is read and confirmed on the upload screen (the Document Reader), not by the orchestrator")
        with self._lock:
            detail = self._safe_detail(event.detail)
            case = Case("(new)", event.borrower_id, event.event_type, event.loan_id, detail)  # raises CaseError for an unknown type; the store gives the id
            svc = self.svc_for(event.borrower_id)
            svc.borrower_row(event.borrower_id)  # an unknown borrower or loan is refused here, before any case exists
            if event.loan_id:
                svc.loan_row(event.loan_id)
                if svc.borrower_of(event.loan_id) != event.borrower_id:
                    raise CaseError(f"{event.loan_id} is not a loan of borrower {event.borrower_id}")
            self.store.add_case(case)
        self._announce(case, None)
        return case

    def _safe_detail(self, given: dict) -> dict:
        """The event's details, safe to save and to show an agent. Every key and value given from outside is masked, not only the free text; text
        aimed at the AI is refused; details far longer than any screen sends are refused. An amount stays a number."""
        outside = {k: v for k, v in given.items() if k not in SYSTEM_DETAIL}
        if len(json.dumps(outside, default=str)) > MAX_DETAIL:
            raise CaseError(f"the event's details are too long (at most {MAX_DETAIL} characters)")
        if "text" in outside:
            outside["text"] = str(outside["text"])
            if not screen_input(outside["text"]).clean:
                raise CaseError("the question holds text that tries to give the AI orders; please ask it in plain words")
        detail = {}
        for key, value in given.items():
            if key in SYSTEM_DETAIL or (key in AMOUNT_DETAIL and self._money(value) is not None):
                detail[key] = value
            else:
                detail.update(mask_structure({key: outside[key]}, self.known.names, self.known.addresses))
        return detail

    def submit(self, event: Event) -> Case:
        """Open a case and run it until it is waiting for the person or handed over."""
        case = self.create(event)
        return self.run(case.case_id)

    def run(self, case_id: str) -> Case:
        case = self._claim(case_id, NEW_ONLY)
        try:
            before = len(case.history)
            case.start("system")
            self._save(case, before)
            return self._analyse(case)
        finally:
            self._release(case_id)

    def resume(self, case_id: str, by: str = "person") -> Case:
        """A person resumes a handed-over case. The analysis runs again from the start (see the module note)."""
        case = self._claim(case_id, HANDED_OVER)
        try:
            before = len(case.history)
            case.resume(by)
            self._save(case, before)
            return self._analyse(case)
        finally:
            self._release(case_id)

    def continue_paused(self, case_id: str, by: str = "system") -> Case:
        """The AI's daily limit has reset: continue a paused case from its checkpoint, replaying the AI answers saved there (D-066)."""
        case = self._claim(case_id, PAUSED)
        try:
            saved = (self.store.checkpoint(case.checkpoint_id) or {}).get("state", {}) if case.checkpoint_id else {}
            before = len(case.history)
            case.continue_paused(by)
            self._save(case, before)
            self._emit_case(case_id, {"kind": "resumed", "replaying": len(saved.get("replay") or []), "steps_done": list(saved.get("done") or [])})
            return self._analyse(case, replay=saved.get("replay") or ())
        finally:
            self._release(case_id)

    def recover(self) -> list[str]:
        """Call once, after a restart, before any new case is opened. A case cut off in the middle ('analysing'), or before its analysis had even begun
        ('new', so nothing would ever run it), is handed over with a checkpoint; a person can then resume it."""
        handed = []
        for was in (ANALYSING, NEW):
            for case_id in self.store.case_ids(state=was):
                with self._lock:
                    if case_id in self._running:
                        continue  # still running in this process
                case = self.store.load_case(case_id)
                before = len(case.history)
                run_id = self._run_id(case)
                reason = ("the process stopped while this case was being analysed; nothing was decided" if was == ANALYSING
                          else "the process stopped before this case was analysed; nothing was decided")
                checkpoint = hand_over(self.store, self.log, run_id, self._asked(case), {"done": [], "skill": "orchestrator", "event": self._event_state(case)},
                                       HandOverNeeded(reason, "orchestrator", "resume the case to run the analysis again"), known=self.known)
                case.hand_over(reason, checkpoint.checkpoint_id, "system")
                self._save(case, before)
                handed.append(case_id)
        return handed

    def decide(self, case_id: str, outcome: str, *, chosen: str | None = None, reason: str = "", decided_by: str = "the person at this computer") -> Case:
        """The person approves, changes or rejects. The decision is recorded (skill 42); an approved or changed plan becomes the baseline (skill 43)."""
        with self._lock:
            case = self.store.load_case(case_id)
            before = len(case.history)
            decision = case.decide(outcome, "person", chosen, reason)  # raises CaseError: not a person, not waiting, unverified, no reason, already decided
            proposal = case.proposal
            extra = self.store.extra(case_id)
            record = Decision(case.borrower_id, case.loan_id or "-", case.event_type, tuple(proposal.options), proposal.recommended, decision["chosen"], reason.strip(),
                              ENGINE_VERSION, DATASET_VERSION, extra.get("numbers_shown", {}), decided_by)
            decision_id = self.store.record_decision(record, known=self.known)  # refused if the person's words contain personal data; the case stays waiting
            baselines = self._save_baselines(case, decision, decision_id, extra) if outcome != "reject" else []
            decision["decision_id"] = decision_id
            decision["decided_by"] = decided_by
            decision["baselines"] = baselines
            self._save(case, before)
            return case

    # ================================================================ the analysis
    def _analyse(self, case: Case, replay=()) -> Case:
        budget = Budget(self.cap_per_run, self.cap_per_day, spent_day=self.store.spent_today())
        client = RecordingClient(self.client_factory(), replay)  # every AI answer is recorded, so a pause can save the work so far
        run = _Run(case, self._run_id(case), R.Route(case.event_type), client, budget, self.log, lambda agent: self._observer(case.case_id, agent))
        try:
            run.svc = self._service_for(case)
            self._check_event(case, run)
            self._route_and_run(run)
            return self._propose(run)
        except _Stop as stop:
            return self._hand_over(case, run, stop)
        except HandOverNeeded as err:  # an agent step that raised instead of returning a hand-over
            return self._hand_over(case, run, _Stop(err.reason, err.failed, err.needed))
        except AIDailyLimit as exc:  # not a failure: the work so far is saved and the case continues when the limit resets (D-066)
            return self._pause(case, run, exc)
        except Exception as exc:  # never a crash, never silent: anything unexpected is a hand-over too
            return self._hand_over(case, run, _Stop(f"an unexpected problem stopped the analysis: {type(exc).__name__}: {exc}", "orchestrator", "a person must look at this case"))
        finally:
            self.store.add_spent_today(budget.spent_run)  # a KeyboardInterrupt skips the handlers above on purpose: the case stays 'analysing' for `recover`
            self._note_ai(case, run)

    def _service_for(self, case: Case) -> LoanPilotService:
        """The shared service, or, for a case started by the news search engine, a copy in which the engine applies the verified market move."""
        m = case.detail.get("news_move")
        if not m:
            return self.svc_for(case.borrower_id)
        try:
            move = MarketMove(Decimal(str(m["delta_pct"])), date.fromisoformat(m["from_date"]), frozenset(m.get("benchmarks") or ()), bool(m.get("fixed_offers")),
                              str(m.get("source_url") or ""), str(m.get("quote") or ""))
        except (KeyError, TypeError, ValueError, InvalidOperation) as exc:
            raise _Stop(f"the news move in this case is not valid: {exc}", "orchestrator", "a person must look at this case") from exc
        return self.svc_for(case.borrower_id).with_market_move(move)

    # ---------------------------------------------------------------- what the event needs
    def _check_event(self, case: Case, run: _Run) -> None:
        d, t = case.detail, case.event_type
        if t == "rate_change":
            self._need(self._date(d.get("effective_date")) is not None, "the date the rate change took effect (detail.effective_date, as YYYY-MM-DD)")
        elif t == "income_change":
            self._need(self._money(d.get("new_monthly_income")) is not None, "the new monthly income (detail.new_monthly_income)")
        elif t == "bonus":
            amount = self._money(d.get("amount"))
            self._need(amount is not None and amount > 0, "the bonus amount (detail.amount)")
        elif t == "new_offer":
            self._need(bool(case.loan_id), "which loan the offer is for")
        elif t == "borrower_question":
            topic = d.get("topic")
            self._need(topic in R.TOPICS, TOPIC_ASK)
            if topic == "refinance":
                self._need(bool(case.loan_id), "which loan the question is about")
            if topic == "loan_order":
                amount = self._money(d.get("amount"))
                self._need(amount is not None and amount > 0, "the amount you could put towards your loans (detail.amount)")  # never picked for the person
            run.route = R.Route(t, topic=topic)

    @staticmethod
    def _need(ok: bool, what: str) -> None:
        if not ok:
            raise _Stop(f"I need from you: {what}", "orchestrator", what, needs=[{"kind": "event_detail", "what": what, "why": "start a new case from the Events screen with this given"}])

    @staticmethod
    def _date(value) -> date | None:
        try:
            return date.fromisoformat(str(value))
        except ValueError:
            return None

    @staticmethod
    def _money(value) -> Decimal | None:
        try:
            d = Decimal(str(value))
        except InvalidOperation:
            return None
        return d if d.is_finite() and 0 <= d <= MAX_AMOUNT else None

    # ---------------------------------------------------------------- the route
    def _route_and_run(self, run: _Run) -> None:
        case, route = run.case, run.route
        first = {"rate_change": (R.MONITOR, R.SCENARIO, R.PLANNER), "income_change": (R.SCENARIO, R.PLANNER), "bonus": (R.SCENARIO, R.PLANNER),
                 "new_offer": (R.MONITOR,), "borrower_question": (R.MONITOR,) if route.topic == "refinance" else (R.PLANNER,)}[case.event_type]
        for step in first:
            self._step(run, step)
        # The Planner chooses the Explainer itself (its one choice); after the Monitor of a refinance case, code does.
        self._step(run, R.EXPLAINER, choose=route.current != R.EXPLAINER)
        self._step(run, R.NUMBER_CHECK)

    def _step(self, run: _Run, step: str, choose: bool = True) -> None:
        if choose:
            try:
                run.route.choose(step)
            except R.RouteError as exc:
                raise _Stop(f"the route refused the step {step}: {exc}", "routing", "a person must decide how to continue") from exc
        self._emit(run, {"kind": "step", "step": step, "status": "started"})
        {R.MONITOR: self._monitor, R.SCENARIO: self._scenario, R.PLANNER: self._planner, R.EXPLAINER: self._explainer, R.NUMBER_CHECK: self._number_check}[step](run)
        run.done.append(step)
        self._emit(run, {"kind": "step", "step": step, "status": "done"})
        self._emit(run, {"kind": "cost", "currency": "rupees", "run_total": str(run.budget.spent_run), "day_total": str(run.budget.spent_day),
                         "cap_per_run": str(self.cap_per_run), "cap_per_day": str(self.cap_per_day), **(self.usage_probe() if self.usage_probe else {})})

    def _note_ai(self, case: Case, run: _Run) -> None:
        """Save which AI really answered this case (and why, if a live AI fell back to the demo model) with the case, and show it on the trace."""
        describe = getattr(run.client, "describe", None)
        if describe is None:
            return
        ai = describe()
        extra = self.store.extra(case.case_id)
        if extra.get("ai") != ai:
            self.store.save_extra(case.case_id, {**extra, "ai": ai}, self.known)
        if ai.get("fallback"):
            self._emit(run, {"kind": "ai", "provider": ai["provider"], "asked": ai.get("asked"), "fallback": ai["fallback"]})

    # ---------------------------------------------------------------- the agents
    def _monitor(self, run: _Run) -> None:
        case, d = run.case, run.case.detail
        since = self._date(d.get("effective_date")) if case.event_type == "rate_change" else None
        if since and not d.get("news_move"):  # the engine lists changes after `since`, so look from the day before: the change itself must be in what is found
            since -= timedelta(days=1)  # (the news engine already gives the day before its move)
        req = MonitorRequest(case.event_type, case.borrower_id, case.loan_id, since=since, question=str(d.get("text") or ""))
        session = start_monitor(run.client, run.svc, req, run.log, run.budget, self.known, observer=run.observer_for("monitor"), **self.model_kw)
        out = session.run_or_hand_over(f"{run.run_id}-monitor", self.store, run.log, self.known)
        self._after("the Refinance Monitor", out, run)
        run.monitor = out

    def _scenario(self, run: _Run) -> None:
        case, d = run.case, run.case.detail
        req = ScenarioRequest(case.event_type, case.borrower_id, case.loan_id, question=str(d.get("text") or ""),
                              amounts=(self._money(d["amount"]),) if case.event_type == "bonus" else (),
                              new_monthly_income=self._money(d["new_monthly_income"]) if case.event_type == "income_change" else None)
        rt = scenario_runtime(run.client, run.svc, req, run.log, run.budget, self.known, observer=run.observer_for("scenario"), **self.model_kw)
        out = run_scenario(req, run.svc, rt, f"{run.run_id}-scenario", self.store, run.log, self.known)
        self._after("the Scenario agent", out, run)
        run.scenario = out

    def _planner(self, run: _Run) -> None:
        case, d = run.case, run.case.detail
        amount = self._money(d.get("amount"))
        req = PlannerRequest(case.event_type, case.borrower_id, case.loan_id, goal=d.get("goal"), question=str(d.get("text") or ""),
                             amounts=(amount,) if amount else (), scenario=run.scenario)
        session = start_planner(run.client, run.svc, req, run.route, run.log, run.budget, self.known, observer=run.observer_for("planner"), **self.model_kw)
        out = session.run_or_hand_over(f"{run.run_id}-planner", self.store, run.log, self.known)
        self._after("the Planner", out, run)
        if out.status == "wants_more_options":
            raise _Stop("the Planner asked for more options to be priced; a person must decide how to continue", "planner", "decide whether to ask for other options")
        if not out.ready_for_explainer:
            raise _Stop("the Planner did not hand a recommendation on to the Explainer", "planner", "a person must decide how to continue")
        run.planner = out

    def _explainer(self, run: _Run) -> None:
        monitor = run.monitor if run.monitor is not None and run.monitor.verdicts else None
        session = start_explainer(run.client, run.planner, monitor, run.log, run.budget, self.known, observer=run.observer_for("explainer"), **self.model_kw)
        out = session.run_or_hand_over(f"{run.run_id}-explainer", self.store, run.log, self.known)
        if out.status == "handed_over":
            run.extra["engine_figures"] = [dict(row) for row in out.fallback]  # the engine's own figures, for the person to read instead
            self._after("the Explainer", out, run)
        run.extra["explainer"], run.extra["session"] = out, session

    def _number_check(self, run: _Run) -> None:
        """The check the route requires before approval: every figure in the text is compared with the engine's, again, by code."""
        out, session = run.extra["explainer"], run.extra["session"]
        problems = number_check(out.paragraphs, out.figures, session.catalog)
        passed = out.number_check_passed and not problems
        run.route.record_number_check(passed)
        self._emit(run, {"kind": "number_check", "passed": passed, "problems": list(problems)})
        if not passed:
            raise _Stop("the explanation did not pass the number check: " + "; ".join(problems or ["the Explainer did not mark it as checked"]), "number check", "a person must read the engine's figures",
                        extra={"engine_figures": [dict(row) for row in session._fallback()]})
        run.route.choose(R.APPROVAL)

    def _after(self, who: str, out, run: _Run) -> None:
        """Stop the case if an agent handed over or needs something only the person can give."""
        if out.status == "handed_over":
            h = out.handover
            raise _Stop(h.reason, h.failed, h.needed, h.checkpoint_id, run.extra)
        if out.status == "needs_information":
            needs = "; ".join(f"{what} ({why})" for what, why in out.needs)
            kinds = {RETURN_NEEDED[0]: "investment_return", FEE_NEEDED[0]: "conversion_fee"}  # exact texts the agents use, never a keyword guess
            raise _Stop(f"{who} needs something only you can give: {needs}", who, "; ".join(what for what, _ in out.needs),
                        needs=[{"kind": kinds.get(what, "other"), "what": what, "why": why} for what, why in out.needs])

    # ================================================================ the proposal
    def _propose(self, run: _Run) -> Case:
        case = run.case
        if not run.route.can_propose():
            raise _Stop("the route did not reach the person's approval through a passed number check", "routing", "a person must decide how to continue")
        out = run.extra["explainer"]
        options, recommended, figures_by_option = self._options(run)
        explanation = "\n\n".join([out.text(), *out.notes, *out.assumptions, out.estimate])
        check = type("Check", (), {"passed": run.route.number_check_passed})()
        proposal = Proposal.from_number_check(options, recommended, explanation, check)
        self.store.save_extra(case.case_id, {
            "options": figures_by_option, "recommended": recommended, "numbers_shown": {f"{f.n}": f.display for f in out.figures},
            "paragraphs": [p.plain({f.n: f.display for f in out.figures}) for p in out.paragraphs], "figures": _plain(out.figures),
            "notes": list(out.notes), "assumptions": list(out.assumptions), "estimate": out.estimate,
            "route": list(run.route.steps), "cost": str(out.cost), "currency": "rupees",
            "paragraph_parts": _plain(out.paragraphs), "tries": out.tries,
            "scenarios": self._scenarios(run), "monitor": self._monitor_summary(run), "planner": self._planner_summary(run)}, self.known)
        before = len(case.history)
        case.propose(proposal, "agent")
        self._save(case, before)
        return case

    @staticmethod
    def _scenarios(run: _Run) -> dict | None:
        """What the Scenario agent priced, for the scenario comparison screen (the engine's own figures)."""
        sc = run.scenario
        if sc is None:
            return None
        return {"options": _plain(sc.options), "warnings": list(sc.warnings), "assumptions": list(sc.assumptions), "failed": [list(x) for x in sc.failed],
                "comparisons": _plain(sc.comparisons)}  # prepay or invest, exactly as the engine gave it (the return is the person's own)

    @staticmethod
    def _monitor_summary(run: _Run) -> dict | None:
        """What the Refinance Monitor found, for the refinance screen: its verdicts with the engine's evidence."""
        m = run.monitor
        if m is None:
            return None
        return {"what_changed": list(m.what_changed), "affected_loans": list(m.affected_loans), "resets": list(m.resets), "alert": m.alert, "estimate": m.estimate,
                "verdicts": _plain(m.verdicts)}

    @staticmethod
    def _planner_summary(run: _Run) -> dict | None:
        """The Planner's goal, rule flags and, for each decision, its recommendation, reasons and what would change it."""
        p = run.planner
        if p is None:
            return None
        return {"goal": p.goal, "goal_note": p.goal_note, "rule_notes": list(p.rule_notes),
                "items": [{"title": r.decision.title, "kind": r.decision.kind, "recommended": r.option.label, "reasons": list(r.reasons), "would_change_if": list(r.would_change_if),
                           "close_with": [c.label for c in r.decision.candidates if c.id in r.close_with],
                           "ranking": ([{"label": c.label, "loan_id": c.loan_id, "flagged": c.flagged, "figures": _plain(c.figures)} for c in r.decision.candidates]
                                       if r.decision.kind == "prepayment_order" else None)}  # the engine's own ranking of the loans, best first
                          for r in p.recommendations]}

    def _options(self, run: _Run) -> tuple[tuple[str, ...], str, dict]:
        """One combined plan (decided with the person): the recommended plan lists every decision's engine-first choice; the other options swap one
        decision's choice for another option the engine did not flag. With one decision the options are simply its options."""
        if run.planner is not None:
            recs = run.planner.recommendations
            parts = []  # per decision: [(label, candidate, is_recommended)]
            for rec in recs:
                d = rec.decision
                ordered = [next(c for c in d.candidates if c.id == i) for i in rec.engine_order]  # the engine's order, flagged options left out
                rows = [(self._label(c), c, c.id == rec.recommended) for c in ordered]
                parts.append((d, rows))
            plans: dict[str, list] = {}
            single = len(parts) == 1
            base = [next(r for r in rows if r[2]) for _, rows in parts]
            name = lambda picks: picks[0][0] if single else "; ".join(f"{d.title}: {p[0]}" for (d, _), p in zip(parts, picks))  # noqa: E731
            plans[name(base)] = base
            for i, (d, rows) in enumerate(parts):
                for r in rows:
                    if r[2]:
                        continue
                    picks = list(base)
                    picks[i] = r
                    plans.setdefault(name(picks), picks)
            recommended = name(base)
            figures = {n: {"decisions": [{"decision": d.title, "kind": d.kind, "loan_id": p[1].loan_id or d.loan_id, "choice": p[0], "figures": _plain(p[1].figures)}
                                         for (d, _), p in zip(parts, picks)]} for n, picks in plans.items()}
            return tuple(plans), recommended, figures
        verdicts = run.monitor.verdicts
        plan = "; ".join(f"{v.loan_id}: {v.verdict}" for v in verdicts)
        stay = "; ".join(f"{v.loan_id}: {STAY}" for v in verdicts)
        options = (plan,) if plan == stay else (plan, stay)  # doing nothing is always possible
        figures = {n: {"decisions": [{"decision": "Switch or stay", "kind": "verdict", "loan_id": v.loan_id, "choice": v.verdict if n == plan else STAY, "figures": {}} for v in verdicts]} for n in options}
        return options, plan, figures

    @staticmethod
    def _label(c) -> str:
        return c.label

    # ================================================================ hand-over, saving, tracing
    def _hand_over(self, case: Case, run: _Run, stop: _Stop) -> Case:
        before = len(case.history)
        checkpoint_id = stop.checkpoint_id
        if checkpoint_id is None:  # the agent's own hand-over already saved one; otherwise save one here
            state = {"done": list(run.done), "route": list(run.route.steps), "skill": "orchestrator", "event": self._event_state(case)}
            checkpoint_id = hand_over(self.store, run.log, run.run_id, self._asked(case), state, HandOverNeeded(stop.reason, stop.failed, stop.needed), known=self.known).checkpoint_id
        extra = {"handover": {"reason": stop.reason, "failed": stop.failed, "needed": stop.needed, "checkpoint_id": checkpoint_id, "steps_done": list(run.done)}}
        if stop.extra.get("engine_figures"):
            extra["engine_figures"] = stop.extra["engine_figures"]
        if stop.needs:
            extra["needs"] = stop.needs
        self.store.save_extra(case.case_id, extra, self.known)
        if case.state == ANALYSING:
            case.hand_over(stop.reason, checkpoint_id, "system")
        self._save(case, before)
        return case

    def _pause(self, case: Case, run: _Run, exc: AIDailyLimit) -> Case:
        """Save every AI answer of this run in a checkpoint and pause the case until the limit resets. If the work cannot be saved, hand over."""
        recorded = list(run.client.recorded)
        state = {"done": list(run.done), "route": list(run.route.steps), "skill": "orchestrator", "event": self._event_state(case),
                 "paused_for": "the AI's daily limit", "replay": recorded}
        try:
            checkpoint_id = self.store.save_checkpoint(run.run_id, state, known=self.known)
        except PersonalDataError:
            return self._hand_over(case, run, _Stop(f"{exc}, and the work so far could not be saved to continue later", "orchestrator",
                                                    "resume the case after the AI's daily limit has reset"))
        reason = f"paused: {exc}; the work so far is saved and the case continues by itself when the limit resets"
        self.log.write(run.run_id, "orchestrator", "paused", reason=str(exc), checkpoint=checkpoint_id, answers_saved=len(recorded))
        resets = (self.usage_probe() or {}).get("requests_reset_at") if self.usage_probe else None
        self.store.save_extra(case.case_id, {**self.store.extra(case.case_id), "paused": {
            "reason": str(exc), "checkpoint_id": checkpoint_id, "steps_done": list(run.done), "answers_saved": len(recorded), "resets_at": resets}}, self.known)
        before = len(case.history)
        case.pause(reason, checkpoint_id, "system")
        self._save(case, before)
        return case

    def _event_state(self, case: Case) -> dict:
        return {"event_type": case.event_type, "loan_id": case.loan_id, "detail": case.detail}

    @staticmethod
    def _asked(case: Case) -> str:
        return f"look into a {case.event_type.replace('_', ' ')}"

    def _run_id(self, case: Case) -> str:
        return f"{case.case_id}-a{sum(1 for t in case.history if t.to_state == ANALYSING) or 1}"

    def _save(self, case: Case, before: int) -> None:
        self.store.save_case(case)
        self._announce(case, before)

    def _announce(self, case: Case, before: int | None) -> None:
        for t in case.history[before or 0:]:
            self._emit_case(case.case_id, {"kind": "case_state", "from": t.from_state, "to": t.to_state, "by": t.by, "note": t.note})
        if before is None:
            self._emit_case(case.case_id, {"kind": "case_state", "from": None, "to": case.state, "by": "system", "note": "case opened"})

    def _emit(self, run: _Run, event: dict) -> None:
        self._emit_case(run.case.case_id, event)

    def _emit_case(self, case_id: str, event: dict) -> None:
        event = {"case_id": case_id, **event}
        self.store.add_trace(case_id, event, self.known)
        if self.observer:
            self.observer(event)

    def _observer(self, case_id: str, agent: str) -> Callable[[dict], None]:
        return lambda event: self._emit_case(case_id, {**event, "agent": agent})

    def _claim(self, case_id: str, wanted: str) -> Case:
        """Load the case and stop a second run of the same case at once."""
        with self._lock:
            if case_id in self._running:
                raise CaseError(f"case {case_id} is already running")
            case = self.store.load_case(case_id)
            if (wanted == NEW_ONLY and case.state != "new") or (wanted in (HANDED_OVER, PAUSED) and case.state != wanted):
                raise CaseError(f"case {case_id} is {case.state}; " + {NEW_ONLY: "only a new case can be run", HANDED_OVER: "only a handed-over case can be resumed",
                                                                        PAUSED: "only a paused case can be continued"}[wanted])
            self._running.add(case_id)
            return case

    def _release(self, case_id: str) -> None:
        with self._lock:
            self._running.discard(case_id)

    # ================================================================ baselines (skill 43)
    def _save_baselines(self, case: Case, decision: dict, decision_id: str, extra: dict) -> list[str]:
        chosen = (extra.get("options") or {}).get(decision["chosen"])
        if chosen is None:
            return []  # the person chose their own plan: nothing the engine priced to save
        saved = []
        by_loan: dict[str, list] = {}
        for item in chosen["decisions"]:
            loan = item.get("loan_id") or case.loan_id
            if loan:
                by_loan.setdefault(loan, []).append(item)
        for loan_id, items in by_loan.items():
            plan = {"case_id": case.case_id, "event": case.event_type, "chosen": decision["chosen"], "decisions": items}
            saved.append(self.store.save_baseline(loan_id, plan, decision_id, known=self.known))
        return saved


NEW_ONLY = "new"
