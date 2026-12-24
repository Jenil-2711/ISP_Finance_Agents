"""The backend: one FastAPI app for every agent (plan items 6.1 to 6.3, architecture section 8).

Run: uvicorn loanpilot.backend.app:app

  * cases: an event starts a case that runs the five-agent route in the background (`workflow/orchestrator.py`); the live trace is a
    server-sent event stream; only a person decides (`/decision`), and a handed-over case can be resumed;
  * the values only a person can give (the repricing fee, the expected investment return) have their own endpoints and are never
    tool inputs (ADR 0001);
  * portfolio, loan, chart and rules endpoints read the engine; nothing here calculates and nothing here can move money;
  * the Document Reader's routes (upload a letter, confirm the details) are part of the same app, unchanged;
  * everything a case leaves behind is saved in one SQLite file (`workflow/sqlite_store.py`), or in Postgres when LOANPILOT_DATABASE_URL is set
    (`workflow/postgres_store.py`: the hosted backend, whose disk is wiped at every restart);
  * a case paused at the live AI's daily limit (D-066) is continued by itself, from its checkpoint, once the limit has reset: a small thread
    looks every few minutes (LOANPILOT_RESUME_EVERY_SECONDS, 300) and once at start, oldest case first.

The AI is chosen by `LOANPILOT_PROVIDER` (`providers.py`, D-061): demo (the default), gemini (free tier, GEMINI_API_KEY) or anthropic
(ANTHROPIC_API_KEY). With no key the case agents run on the labelled demo model (`demo_model.py`) and the app says so; a live AI whose
first call in a case fails falls back to the demo model for that case, and the case says why. Keys are read from the environment only,
never stored, never sent to the browser.
"""

import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal, InvalidOperation
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from datetime import date, datetime, timedelta, timezone

from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

from ..agent import RunLog
from ..dataset.config import DATASET_VERSION
from ..llm import DEFAULT_PRICING, USD_TO_INR, Pricing
from ..own_loans import CannotAdd, OwnLoans, is_own
from ..service import LoanPilotService, NotFound
from ..store import KnownPersonalData, PersonalDataError, _plain
from ..workflow.cases import CaseError
from ..agents.document_reader import ocr
from ..workflow.orchestrator import ENGINE_VERSION, MAX_AMOUNT, Event, Orchestrator, UnsupportedEvent
from ..workflow.sqlite_store import open_store
from .demo_model import DemoModel
from .. import providers
from .alerts import Alerts
from .approval import ApprovalGate, Refused
from .durable_log import DurableLog
from .limits import DayLimits, LetterLimit
from .news_routes import add_news
from .security_log import RefusalLogger, SecurityLog

DEMO_NOTE = "Demo mode: no AI key is set, so the agents run on a scripted stand-in. Every figure still comes from the calculation engine, and every check still runs."
LIVE_NOTE = "Live mode: the agents use the Claude API. Every figure still comes from the calculation engine, and every check still runs."
ACTIVE = ("new", "analysing")
# The cost caps, in rupees (D-051). Set on 20 Dec 2026 from the demo cases' measured input (about 8,000 to 20,000 tokens a case over 5 to 10 model
# calls) at the real prices: a case should cost about 5 to 25 rupees, so a run may spend up to 50 and a day up to 500 (ten of the costliest cases).
# Measure the first live cases and change these if they cost more. The environment (LOANPILOT_COST_CAP_PER_*) overrides both.
COST_CAP_PER_RUN, COST_CAP_PER_DAY = "50", "500"
DEFAULT_PRICES_NOTE = (f"Claude Sonnet 5.5 list price at {USD_TO_INR} rupees per dollar: {DEFAULT_PRICING.input_per_mtok} per million input tokens, "
                       f"{DEFAULT_PRICING.output_per_mtok} per million output tokens")
DOCS_PATHS = {"/openapi.json", "/docs", "/docs/oauth2-redirect", "/redoc"}
WEB = Path(__file__).resolve().parents[1] / "screens"  # every page of the website, screen 9 (confirm.html) included
STATIC = {"app.js": "text/javascript", "style.css": "text/css", "charts.js": "text/javascript", "format.js": "text/javascript", "shell.js": "text/javascript", "shell.css": "text/css", "case-logic.js": "text/javascript", "cases.js": "text/javascript"}  # the only files served under /static


class EventIn(BaseModel):
    event_type: str
    borrower_id: str
    loan_id: str | None = None
    detail: dict = Field(default_factory=dict)


class DecisionIn(BaseModel):
    outcome: str  # approve, change or reject
    chosen: str | None = None
    reason: str = ""
    pin: str | None = None  # only when LOANPILOT_APPROVAL_PIN is set (approval.py); never saved, never logged


class ConversionFeeIn(BaseModel):
    loan_id: str
    fee: str | float | int  # rupees, as the person gave it


class HelpIn(BaseModel):
    message: str


class InvestmentReturnIn(BaseModel):
    borrower_id: str
    annual_return_pct: str | float | int
    return_basis: str  # "before tax" or "after tax"


class OwnLoanIn(BaseModel):
    letter_id: str  # a letter this person confirmed
    monthly_income: str | float | int  # everything from here on is the person's to give, never assumed (ADR 0001)
    monthly_expenses: str | float | int
    savings: str | float | int
    credit_score: str | int
    employment_type: str
    lender_type: str | None = None  # asked only when LoanPilot does not know the lender
    rate_today: str | float | int | None = None  # asked only for a loan on an unknown lender's own rate
    rate_unchanged: bool = False  # and, after a reset, whether that has been the rate since the start
    paid_on_time: bool = False  # every EMI on time and nothing extra: the engine's balance is right only then


def money(value, what: str) -> Decimal:
    try:
        d = Decimal(str(value))
    except InvalidOperation:
        raise HTTPException(422, f"{what} must be a number") from None
    if not d.is_finite():
        raise HTTPException(422, f"{what} must be a number")
    if abs(d) > MAX_AMOUNT:
        raise HTTPException(422, f"{what} is too large to be right")
    return d


def pricing_from_environment() -> Pricing | None:
    a, b = os.environ.get("LOANPILOT_PRICE_INPUT_PER_MTOK"), os.environ.get("LOANPILOT_PRICE_OUTPUT_PER_MTOK")
    return Pricing(Decimal(a), Decimal(b)) if a and b else None  # else the real Sonnet 5.5 prices in llm.DEFAULT_PRICING stand


class Latest:
    """The newest answer of a slow question, never waited for longer than `patience` seconds once there has been one answer.

    Each `get` asks again in the background (one question at a time); if it does not come back in time, the previous answer is given."""

    def __init__(self, ask, patience: float = 1.0):
        self._ask, self._patience, self._lock, self._running, self._value = ask, patience, threading.Lock(), None, ask()

    def _work(self, done: threading.Event) -> None:
        try:
            self._value = self._ask()
        except Exception:  # noqa: S110 - the database did not answer: the last known answer stands, and the next `get` asks again
            pass
        finally:
            with self._lock:
                self._running = None
            done.set()

    def get(self):
        with self._lock:
            running = self._running
            done = threading.Event() if running is None else running
            if running is None:
                self._running = done
                threading.Thread(target=self._work, args=(done,), name="health", daemon=True).start()
        done.wait(self._patience)
        return self._value


def create_app(*, data_dir: str | Path | None = None, svc: LoanPilotService | None = None, client_factory=None, mode: str | None = None,
               cap_per_run: Decimal | None = None, cap_per_day: Decimal | None = None, workers: int = 4, news_loop: bool | None = None,
               news_fetcher=None, news_client_factory=None, resume_every: float | None = None, help_client_factory=None, approval_pin: str | None = None) -> FastAPI:
    data = Path(data_dir or os.environ.get("LOANPILOT_DATA_DIR") or ".loanpilot")
    svc = svc or LoanPilotService()
    store = open_store(data)  # Postgres when LOANPILOT_DATABASE_URL is set (the hosted backend), else the SQLite file
    own = OwnLoans(svc, store)  # signed-in people's own loans, each seen by its owner only (D-085)
    choice = providers.choose()
    mode = mode or ("live" if choice.live else "demo")
    mode_note = choice.note if mode == ("live" if choice.live else "demo") else (LIVE_NOTE if mode == "live" else DEMO_NOTE)
    counter = None
    if choice.live and choice.provider == "gemini":
        from ..gemini import shared_limits

        counter = shared_limits(data, store=store)[1]
    real_ai = client_factory is None and choice.live and mode == "live"  # the news loop runs only with the real AI, never with a test's stand-in
    if client_factory is None:
        client_factory = providers.client_factory(choice, lambda: DemoModel(svc, own.service_for))
    cap_run = cap_per_run if cap_per_run is not None else Decimal(os.environ.get("LOANPILOT_COST_CAP_PER_RUN") or COST_CAP_PER_RUN)
    cap_day = cap_per_day if cap_per_day is not None else Decimal(os.environ.get("LOANPILOT_COST_CAP_PER_DAY") or COST_CAP_PER_DAY)  # empty counts as not set
    pricing = pricing_from_environment() or providers.pricing_for(choice)  # Gemini's free tier: 0 rupees
    prices_note = "from the environment" if pricing_from_environment() else ("Gemini free tier: 0 rupees" if pricing else DEFAULT_PRICES_NOTE)
    usage_probe = counter.status if counter else None  # requests used today, for the cost box and the health check
    if type(store).__name__ == "PostgresStore":  # the hosted backend: its disk is wiped at every restart, so the run log goes into the database too
        RunLog.also = DurableLog(store).add
    orchestrator = Orchestrator(svc, store, client_factory, RunLog(data / "run.jsonl", KnownPersonalData()), cap_per_run=cap_run, cap_per_day=cap_day,
                                pricing=pricing, usage_probe=usage_probe, svc_for=own.service_for)

    for fact in store.facts("conversion_fee"):  # what the person gave before a restart is given again
        own.service_for(fact["subject"]).give_conversion_fee(fact["subject"], Decimal(fact["value"]["fee"]))
    for fact in store.facts("investment_return"):
        own.service_for(fact["subject"]).give_investment_return(fact["subject"], Decimal(fact["value"]["annual_return_pct"]), fact["value"]["return_basis"])
    orchestrator.recover()  # a case cut off by a restart is handed over (with a checkpoint) so a person can resume it

    open_loans: dict[str, int] = {}
    for row in svc.t["loans"]:
        if Decimal(row["outstanding_principal_inr"]) > 0:
            open_loans[row["borrower_id"]] = open_loans.get(row["borrower_id"], 0) + 1

    stream_secret = secrets.token_bytes(32)  # new at every start; a page with an old key reads its case again and gets a new one
    pool = ThreadPoolExecutor(max_workers=workers, thread_name_prefix="case")
    active: set[str] = set()  # cases queued or running, so a stream knows when nothing more will arrive
    lock = threading.Lock()

    def start(case_id: str, job) -> None:
        with lock:
            active.add(case_id)

        def work():
            try:
                job(case_id)
            except Exception as exc:  # the orchestrator hands over by itself; this is the last net, and it is never silent
                orchestrator.log.write(case_id, "backend", "failed", error=f"{type(exc).__name__}: {exc}")
            finally:
                with lock:
                    active.discard(case_id)

        pool.submit(work)

    def ai_has_requests() -> bool:
        if not usage_probe:
            return True  # no daily count to read: try, and a case that meets the limit again simply pauses again (no request is spent)
        status = usage_probe()
        return status["requests_today"] < status["requests_per_day"]

    def resume_paused() -> list[str]:
        """Continue every paused case, oldest first, while the AI has requests left today (D-066). Returns the cases started."""
        started = []
        for case_id in store.case_ids(state="paused"):
            if not ai_has_requests():
                break
            with lock:
                if case_id in active:
                    continue
            start(case_id, orchestrator.continue_paused)
            started.append(case_id)
        return started

    every = resume_every if resume_every is not None else (float(os.environ.get("LOANPILOT_RESUME_EVERY_SECONDS") or 300) if real_ai else 0)
    if every > 0:
        def resumer():
            resume_paused()  # at start too: a case paused before a restart waits in the database
            while not stop_resumer.wait(every):
                try:
                    resume_paused()
                except Exception as exc:  # never silent, never fatal: the next look tries again
                    orchestrator.log.write("resumer", "backend", "failed", error=f"{type(exc).__name__}: {exc}")

        stop_resumer = threading.Event()
        threading.Thread(target=resumer, name="resume-paused", daemon=True).start()

    app = FastAPI(title="LoanPilot", description="One app for all the agents. The AI reasons, code enforces, humans decide.")
    app.state.resume_paused = resume_paused
    gate, limits = ApprovalGate(store, approval_pin), DayLimits(store)
    security = SecurityLog(store, alerts=Alerts(lambda text: store.add_refusal("alert", 0, text)))
    app.add_middleware(LetterLimit, limits=limits)  # inside the refusal log, so a person over the limit is written down too
    app.state.security_log = security
    app.add_middleware(RefusalLogger, log=security)  # every refused request is written down
    app.state.store, app.state.svc, app.state.orchestrator, app.state.mode, app.state.pool, app.state.active = store, svc, orchestrator, mode, pool, active

    def json_response(body, status: int = 200) -> JSONResponse:
        return JSONResponse(json.loads(json.dumps(_plain(body), default=str)), status_code=status)

    def account(request: Request) -> str | None:
        """The signed-in person's account id, set by the hosted backend once Supabase has checked their login (3d-website/host_api.py); None on a
        laptop, or for someone not signed in."""
        return getattr(request.state, "user_id", None)

    # A person's own borrower, loans and cases do not exist for anyone else: the answer is the one for an unknown ID, so nothing is given away.
    def case_or_404(case_id: str, request: Request, key: str = ""):
        try:
            c = store.load_case(case_id)
        except CaseError:
            raise HTTPException(404, f"there is no case {case_id}") from None
        if not own.may_see(c.borrower_id, account(request)) and not (key and hmac.compare_digest(key.encode(), stream_key(case_id).encode())):
            raise HTTPException(404, f"there is no case {case_id}")
        return c

    def stream_key(case_id: str) -> str:
        """A browser's event stream cannot carry a login, so the owner of a private case is given this key for its stream only."""
        return hmac.new(stream_secret, case_id.encode(), hashlib.sha256).hexdigest()

    def loan_or_404(loan_id: str, request: Request) -> LoanPilotService:
        """The service that answers for this loan."""
        try:
            if not own.may_see(loan_id, account(request)):
                raise NotFound(f"there is no loan {loan_id}")
            s = own.service_for(loan_id)
            s.loan_row(loan_id)
            return s
        except NotFound as exc:
            raise HTTPException(404, str(exc)) from None

    def borrower_or_404(borrower_id: str, request: Request) -> LoanPilotService:
        """The service that answers for this borrower."""
        try:
            if not own.may_see(borrower_id, account(request)):
                raise NotFound(f"there is no borrower {borrower_id}")
            s = own.service_for(borrower_id)
            s.borrower_row(borrower_id)
            return s
        except NotFound as exc:
            raise HTTPException(404, str(exc)) from None

    # ================================================================ health
    states = ("new", "analysing", "paused", "waiting_for_approval", "approved", "changed", "rejected", "handed_over", "failed")

    def health_figures() -> dict:
        counts = store.case_counts()
        return {"cost_today": store.spent_today(), "usage": usage_probe() if usage_probe else {}, "cases": {s: counts.get(s, 0) for s in states}}

    figures = Latest(health_figures)  # the host restarts a server whose health check is slow, so the answer never waits for a busy database

    @app.get("/api/health")
    def health():
        now = figures.get()
        fallback = providers.BREAKER.open_reason() if choice.live else None
        return json_response({"status": "ok", "mode": mode, "mode_note": mode_note, "cost_today": now["cost_today"],
                              "provider": choice.provider if choice.live else "demo", "model": choice.model,
                              "fallback": (f"Using the demo model for now: {fallback}." if fallback else None),
                              **now["usage"],
                              "currency": "rupees", "cap_per_run": cap_run, "cap_per_day": cap_day, "prices": prices_note,
                              "dataset_version": DATASET_VERSION, "engine_version": ENGINE_VERSION, "as_of": svc.as_of, "reads_scans": ocr.available(),
                              "cases": now["cases"]})

    # ================================================================ portfolio, loans, charts, rules
    @app.get("/api/borrowers")
    def borrowers(limit: int = 50, offset: int = 0, demo_only: bool = False):
        limit, offset = max(1, min(limit, 200)), max(0, offset)
        rows = [r for r in svc.borrowers.values() if r["is_demo_case"] == "true"] if demo_only else list(svc.borrowers.values())
        page = rows[offset:offset + limit]
        return json_response({"total": len(rows), "offset": offset, "borrowers": [
            {"borrower_id": r["borrower_id"], "employment_type": r["employment_type"], "monthly_net_income": r["monthly_net_income_inr"], "credit_score": r["credit_score"],
             "demo_case_id": r["demo_case_id"] or None, "open_loans": open_loans.get(r["borrower_id"], 0)} for r in page]})

    @app.get("/api/borrowers/{borrower_id}")
    def borrower(borrower_id: str, request: Request):
        svc = borrower_or_404(borrower_id, request)
        overview = svc.borrower_overview(borrower_id)
        loans = [{**svc.loan_overview(loan_id), "rate_story": svc.rate_story(loan_id)} for loan_id in svc.positions_of(borrower_id)]
        cases = [{"case_id": c, "state": store.load_case(c).state, "event_type": store.load_case(c).event_type} for c in store.case_ids(borrower_id=borrower_id)]
        return json_response({"borrower": overview, "loans": loans, "cases": cases})

    @app.get("/api/loans/{loan_id}")
    def loan(loan_id: str, request: Request):
        svc = loan_or_404(loan_id, request)
        return json_response({"loan": svc.loan_overview(loan_id), "lender_name": svc.lender_name[svc.loan_row(loan_id)["lender_id"]] if is_own(loan_id) else None, "rate_story": svc.rate_story(loan_id), "baseline": store.current_baseline(loan_id)})

    @app.get("/api/loans/{loan_id}/charts")
    def loan_charts(loan_id: str, request: Request):
        svc = loan_or_404(loan_id, request)
        return json_response(svc.loan_charts(loan_id))

    @app.get("/api/loans/{loan_id}/charts/scenarios")
    def scenario_chart(loan_id: str, request: Request):
        svc = loan_or_404(loan_id, request)
        return json_response(svc.scenario_chart(loan_id))

    @app.get("/api/loans/{loan_id}/charts/refinance/{offer_id}")
    def refinance_chart(loan_id: str, offer_id: str, request: Request):
        svc = loan_or_404(loan_id, request)
        try:
            return json_response(svc.refinance_chart(loan_id, offer_id))
        except NotFound as exc:
            raise HTTPException(404, str(exc)) from None

    @app.get("/api/benchmark-changes")
    def benchmark_changes(since: str | None = None, until: str | None = None, limit: int = 20):
        """The benchmark changes the engine found in its rate history (newest first), and how many open loans each reaches."""
        try:
            first = date.fromisoformat(since) if since else date(svc.as_of.year, 1, 1)
            last = date.fromisoformat(until) if until else None
        except ValueError:
            raise HTTPException(422, "dates must look like 2026-12-04") from None
        try:
            return json_response(svc.benchmark_moves(first, last, max(1, min(limit, 50))))
        except ValueError as exc:  # for example a start date later than the end date
            raise HTTPException(422, str(exc)) from None

    @app.get("/api/rules/{loan_id}")
    def rules(loan_id: str, request: Request):
        svc = loan_or_404(loan_id, request)
        return json_response(svc.rules_panel(loan_id))

    # ================================================================ events and cases
    def within_limit(kind: str, request: Request) -> None:
        no = limits.take(kind, account(request))
        if no:
            raise HTTPException(429, no)

    @app.post("/api/events", status_code=202)
    def post_event(body: EventIn, request: Request):
        if {"news_move", "news"} & set(body.detail):  # only the news engine, after its code checks, may start a case with a market move
            raise HTTPException(422, "a news move cannot be given through this endpoint")
        borrower_or_404(body.borrower_id, request)
        within_limit("cases", request)
        try:
            case = orchestrator.create(Event(body.event_type, body.borrower_id, body.loan_id, body.detail))
        except NotFound as exc:
            limits.give_back("cases", account(request))
            raise HTTPException(404, str(exc)) from None
        except CaseError as exc:  # an unknown event type, a letter (it has its own screen), a loan that is not the borrower's
            limits.give_back("cases", account(request))
            raise HTTPException(422, str(exc)) from None
        if account(request):  # the person's own case: it floats in their sphere (D-070)
            store.set_owner("case", case.case_id, account(request))
        start(case.case_id, orchestrator.run)
        return json_response({"case_id": case.case_id, "state": case.state, "mode": mode, "stream": f"/api/cases/{case.case_id}/stream"}, 202)

    def own_items(user: str) -> tuple[list[dict], list[dict]]:
        """The person's own cases and confirmed letters, newest first."""
        cases_out, letters = [], []
        for item in reversed(store.owned_by(user)):
            if item["kind"] == "letter":
                terms = item["record"].get("terms") or {}
                letters.append({"letter_id": item["item_id"], "confirmed_at": item["at"], "lender_known": own.lender_known(terms.get("lender")), "asks_rate": own.asks_rate(terms), **item["record"]})
                continue
            if item["kind"] != "case":
                continue
            try:
                c = store.load_case(item["item_id"])
            except (KeyError, LookupError, CaseError):
                continue  # a case removed since
            proposal = c.to_dict().get("proposal") or {}
            cases_out.append({"case_id": c.case_id, "state": c.state, "event_type": c.event_type, "borrower_id": c.borrower_id, "loan_id": c.loan_id,
                              "started_at": item["at"], "recommended": proposal.get("recommended")})
        return cases_out, letters

    @app.get("/api/me")
    def me(request: Request):
        """The signed-in person's own cases and confirmed letters, newest first, for their sphere. Nothing for someone not signed in."""
        user = account(request)
        if not user:
            return json_response({"signed_in": False, "cases": [], "letters": [], "borrower_id": None, "about": None, "loans": []})
        cases_out, letters = own_items(user)
        borrower_id, person = own.person(user) or (None, {"about": None, "loans": []})
        added = {l["letter_id"]: l["row"]["loan_id"] for l in person["loans"]}
        loans = [{"loan_id": l["row"]["loan_id"], "lender_name": l["lender_name"], "loan_type": l["row"]["loan_type"], "balance": l["row"]["outstanding_principal_inr"],
                  "emi": l["row"]["emi_inr"], **own_loan_figures(borrower_id, l["row"]["loan_id"])} for l in person["loans"]]
        return json_response({"signed_in": True, "cases": cases_out, "letters": [{**l, "loan_id": added.get(l["letter_id"])} for l in letters],
                              "borrower_id": borrower_id, "about": person["about"], "loans": loans})

    def own_loan_figures(borrower_id: str, loan_id: str) -> dict:
        """The engine's figures for the windows of the person's sphere."""
        s = own.service_for(loan_id)
        status, story, person = s.loan_overview(loan_id)["status"], s.rate_story(loan_id), s.borrower_overview(borrower_id)
        return {"rate_now_pct": status.rate_now_pct, "months_left": status.months_left_projected, "emis_paid": status.emis_paid, "next_reset": story.get("next_reset"),
                "next_rate_pct": story.get("next_rate_pct"), "breaches": len(s.rules_panel(loan_id)["breaches"]),
                "emi_share_pct": person["emi_share_pct"], "affordability": person["affordability"].status}

    @app.post("/api/me/loans", status_code=201)
    def add_own_loan(body: OwnLoanIn, request: Request):
        """A letter the person confirmed becomes a loan in their own portfolio (own_loans.py). Only its owner ever sees it."""
        user = account(request)
        if not user:
            raise HTTPException(401, "Please sign in to add your own loan.")
        letter = next((i for i in store.owned_by(user) if i["kind"] == "letter" and i["item_id"] == body.letter_id), None)
        if letter is None:
            raise HTTPException(404, "There is no confirmed letter of yours with that ID. Please upload it and confirm it first.")
        about = body.model_dump(include={"monthly_income", "monthly_expenses", "savings", "credit_score", "employment_type"})
        try:
            borrower_id, loan_id = own.add(user, body.letter_id, letter["record"].get("terms") or {}, about, body.lender_type, body.paid_on_time, body.rate_today, body.rate_unchanged)
        except CannotAdd as exc:
            raise HTTPException(422, str(exc)) from None
        return json_response({"borrower_id": borrower_id, "loan_id": loan_id}, 201)

    # ================================================================ LoanPilot Help (D-073): signed-in people only, history kept 3 months
    from ..help import assistant as helper

    help_factory = help_client_factory if help_client_factory is not None else ((lambda: providers.live_client(choice)) if real_ai else None)

    def help_user(request: Request) -> str:
        user = account(request)
        if not user:
            raise HTTPException(401, "Please sign in to use LoanPilot Help.")
        return user

    def help_left(user: str) -> int:
        """Purge what is older than 3 months, then count today's questions (the day is UTC's)."""
        now = datetime.now(timezone.utc)
        store.purge_help_messages((now - timedelta(days=helper.RETENTION_DAYS)).isoformat(timespec="microseconds"))
        today = now.replace(hour=0, minute=0, second=0, microsecond=0).isoformat(timespec="microseconds")
        return max(0, helper.DAILY_QUESTIONS - store.help_questions_since(user, today))

    @app.get("/api/help")
    def help_history(request: Request):
        user = help_user(request)
        left = help_left(user)
        return json_response({"messages": store.help_messages(user), "left_today": left, "keep_days": helper.RETENTION_DAYS, "per_day": helper.DAILY_QUESTIONS})

    @app.post("/api/help")
    def help_ask(body: HelpIn, request: Request):
        user = help_user(request)
        left = help_left(user)
        if not body.message.strip():
            raise HTTPException(422, "Please type a question.")
        if left <= 0:
            return json_response({"reply": f"You have asked {helper.DAILY_QUESTIONS} questions today, the most for one day. Please come back tomorrow.",
                                  "kind": "limit", "left_today": 0, "messages": []})
        store.add_help_message(user, "you", body.message[:helper.MAX_QUESTION])
        cases_out, _ = own_items(user)
        r = helper.answer(body.message, cases=cases_out, client=help_factory() if help_factory else None)
        store.add_help_message(user, "help", r.text)
        if r.text == helper.ORDERS:
            security.write("POST /api/help", 200, "a question that tries to give the AI orders was refused", user)
        return json_response({"reply": r.text, "kind": r.kind, "left_today": left - 1, "messages": store.help_messages(user)[-2:]})

    @app.post("/api/help/clear")
    def help_clear(request: Request):
        user = help_user(request)
        return json_response({"cleared": store.clear_help_messages(user)})

    @app.get("/api/cases")
    def cases(request: Request, borrower_id: str | None = None, state: str | None = None):
        return json_response({"cases": [{"case_id": k.case_id, "state": k.state, "event_type": k.event_type, "borrower_id": k.borrower_id, "loan_id": k.loan_id}
                                        for k in map(store.load_case, store.case_ids(state=state, borrower_id=borrower_id)) if own.may_see(k.borrower_id, account(request))]})

    @app.get("/api/cases/{case_id}")
    def case(case_id: str, request: Request):
        c = case_or_404(case_id, request)
        extra = store.extra(case_id)
        case_mode = "demo" if (extra.get("ai") or {}).get("provider") == "demo" else mode  # a case that fell back says so
        return json_response({"case": c.to_dict(), "extra": extra, "mode": case_mode, "running": case_id in active,
                              "approval": gate.state(case_id, account(request)), **({"stream_key": stream_key(case_id)} if is_own(c.borrower_id) else {})})

    @app.get("/api/cases/{case_id}/stream")
    def stream(case_id: str, request: Request, after: int = 0, key: str = ""):
        """The live trace as server-sent events. A browser that reconnects sends Last-Event-ID, and gets only what it missed."""
        case_or_404(case_id, request, key)
        try:
            seq = int(request.headers.get("last-event-id") or after)
        except ValueError:
            seq = after

        def events():
            nonlocal seq
            quiet = 0.0
            while True:
                with lock:
                    running = case_id in active
                asked = time.monotonic()
                rows = store.trace(case_id, seq)
                took = time.monotonic() - asked
                for r in rows:
                    seq = r["seq"]
                    quiet = 0.0
                    yield f"id: {seq}\nevent: {r['kind']}\ndata: {json.dumps(_plain(r), default=str)}\n\n"
                if not rows and not running:  # nothing queued, nothing running, nothing left to read: the case has settled
                    final = store.load_case(case_id)
                    yield f"event: end\ndata: {json.dumps({'case_id': case_id, 'state': final.state})}\n\n"
                    return
                if not rows:
                    wait = min(1.0, max(0.05, 4 * took))  # a distant database is asked less often, so people watching never starve everyone else
                    time.sleep(wait)
                    quiet += wait + took
                    if quiet >= 10:
                        quiet = 0.0
                        yield ": keep-alive\n\n"

        return StreamingResponse(events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    @app.post("/api/cases/{case_id}/decision")
    def decision(case_id: str, body: DecisionIn, request: Request):
        """The person approves, changes or rejects. No agent has a way to call this; approval.py says which person may."""
        case_or_404(case_id, request)
        try:
            who = gate.check(case_id, account(request), body.pin)
        except Refused as exc:
            raise HTTPException(exc.status, exc.reason) from None
        try:
            done = orchestrator.decide(case_id, body.outcome, chosen=body.chosen, reason=body.reason, decided_by=who)
        except CaseError as exc:
            raise HTTPException(409, str(exc)) from None
        except PersonalDataError as exc:
            raise HTTPException(422, "your words contain personal data (a name, address or number), so the decision was not saved; please say it without them") from exc
        if account(request):  # which account it was: kept apart from the record, which anyone can read
            store.set_owner("decision", done.decision["decision_id"], account(request))
        return json_response({"case": done.to_dict(), "extra": store.extra(case_id)})

    @app.post("/api/cases/{case_id}/resume", status_code=202)
    def resume(case_id: str, request: Request):
        c = case_or_404(case_id, request)
        with lock:
            busy = case_id in active
        if c.state != "handed_over" or busy:
            raise HTTPException(409, f"case {case_id} is {c.state}{' and still running' if busy else ''}; only a handed-over case can be resumed")
        within_limit("cases", request)
        seen = len(store.trace(case_id))  # taken before the job starts, so the stream shows the whole new run and nothing of the old one
        start(case_id, orchestrator.resume)
        return json_response({"case_id": case_id, "state": c.state, "stream": f"/api/cases/{case_id}/stream?after={seen}"}, 202)

    # ================================================================ the values only the person can give (ADR 0001)
    @app.post("/api/facts/conversion-fee")
    def conversion_fee(body: ConversionFeeIn, request: Request):
        svc = loan_or_404(body.loan_id, request)
        fee = money(body.fee, "the fee")
        try:
            svc.give_conversion_fee(body.loan_id, fee)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from None
        store.save_fact("conversion_fee", body.loan_id, {"fee": str(fee)})
        return json_response({"saved": True, "loan_id": body.loan_id, "fee": fee})

    @app.post("/api/facts/investment-return")
    def investment_return(body: InvestmentReturnIn, request: Request):
        svc = borrower_or_404(body.borrower_id, request)
        pct = money(body.annual_return_pct, "the return")
        try:
            svc.give_investment_return(body.borrower_id, pct, body.return_basis)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from None
        store.save_fact("investment_return", body.borrower_id, {"annual_return_pct": str(pct), "return_basis": body.return_basis})
        return json_response({"saved": True, "borrower_id": body.borrower_id, "annual_return_pct": pct, "return_basis": body.return_basis})

    # ================================================================ the pages (one page, plain JavaScript, no build step, nothing from the internet)
    @app.get("/", response_class=HTMLResponse)
    def home() -> str:
        return (WEB / "index.html").read_text(encoding="utf-8")

    @app.get("/static/{name}")
    def static(name: str):
        if name not in STATIC:  # an allow-list, so no path can reach any other file
            raise HTTPException(404, "not found")
        return FileResponse(WEB / name, media_type=STATIC[name], headers={"Cache-Control": "no-cache"})

    # ================================================================ the news search engine (the Refinance Monitor's brain); before the Document Reader's /api/{session}/... routes, which would catch /api/news/check
    add_news(app, data=data, svc=svc, store=store, orchestrator=orchestrator, start=start, json_response=json_response, mode=mode, cap_run=cap_run,
             cap_day=cap_day, pricing=pricing, within_limit=within_limit, loop=real_ai if news_loop is None else news_loop, fetcher=news_fetcher,
             client_factory=news_client_factory if news_client_factory is not None else ((lambda: providers.live_client(choice)) if real_ai else None))  # the live AI only, never the demo fallback: news needs the live AI

    # ================================================================ the Document Reader's routes, part of the same app and unchanged
    from ..agents.document_reader.webapp import app as reader
    from ..agents.document_reader.webapp import confirm as reader_confirm

    @app.get("/upload", response_class=HTMLResponse)
    def upload_page() -> str:
        """Screen 9, the Document Reader's page, now at /upload (the home page is the portfolio)."""
        return (WEB / "confirm.html").read_text(encoding="utf-8")

    @app.post("/api/{session}/confirm")
    def confirm_letter(session: str, request: Request, demo: bool = False):
        """The Document Reader's confirm, unchanged; a signed-in person's confirmed letter is also remembered as theirs (D-070): the loan terms only.
        A letter read in the site's demo is nobody's."""
        out = reader_confirm(session)
        if account(request) and out.get("confirmed") and not demo:
            terms = {f["key"]: f["value"] for f in out["fields"] if f["value"] not in (None, "")}
            store.set_owner("letter", session, account(request), {"terms": terms, "reader": {
                "read": sum(1 for f in out["fields"] if f["citation"] and f["status"] != "entered by you"), "changed": out["confirmed"]["changes"]}})
        return out

    for route in reader.router.routes:
        if getattr(route, "path", None) not in DOCS_PATHS:
            app.router.routes.append(route)

    return app


_APP: FastAPI | None = None


def __getattr__(name: str):
    """`uvicorn loanpilot.backend.app:app` builds the app on first use, so importing this module opens no database and loads no data."""
    global _APP
    if name == "app":
        if _APP is None:
            _APP = create_app()
        return _APP
    raise AttributeError(name)
