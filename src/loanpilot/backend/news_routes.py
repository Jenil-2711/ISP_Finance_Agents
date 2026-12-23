"""The news search engine inside the web server: a background check every 15 minutes, the notices (banners), the status for the
footer, and the recorded-news replay for when the network fails.

The check runs only with the live AI (it depends on it). With no key it is paused and the footer says so; the recorded news can still
be replayed, read by the scripted stand-in and checked by the same code.
"""

import os
import threading
from decimal import Decimal
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel

from ..agent import RunLog
from ..store import KnownPersonalData
from ..news.engine import NewsEngine
from ..news.store import open_news_store

INTERVAL_MIN = 15
FAIL_LIMIT = 4  # a source that fails this many checks in a row (one hour) makes the footer say "news check partly paused"


class ReplayIn(BaseModel):
    planted: bool = False  # also replay the clearly labelled planted article (the "hidden instruction stopped" moment)


def add_news(app: FastAPI, *, data: Path, svc, store, orchestrator, start, json_response, mode: str, cap_run: Decimal, cap_day: Decimal, pricing,
             loop: bool, fetcher, client_factory, within_limit=lambda kind, request: None) -> NewsEngine:
    news_store = open_news_store(data)  # Postgres on the hosted backend, next to the cases (D-069)
    if fetcher is None and client_factory is not None:
        from ..news.fetch import HttpFetcher, allowed_hosts, load_sources

        fetcher = HttpFetcher(allowed_hosts(load_sources()))
    engine = NewsEngine(svc, orchestrator, store, news_store, RunLog(data / "run.jsonl", KnownPersonalData()), fetcher=fetcher,
                        client_factory=client_factory, start_case=lambda case_id: start(case_id, orchestrator.run),
                        cap_per_run=cap_run, cap_per_day=cap_day, pricing=pricing)
    interval = float(os.environ.get("LOANPILOT_NEWS_INTERVAL_MIN", INTERVAL_MIN))
    fail_limit = int(os.environ.get("LOANPILOT_NEWS_FAIL_LIMIT", FAIL_LIMIT))
    busy = threading.Lock()  # one check at a time: the loop, "check now" and a replay never overlap
    stop = threading.Event()
    app.state.news, app.state.news_stop = engine, stop

    def note_blocked(report) -> None:
        """An article stopped because it holds text aimed at the AI goes into the security log too."""
        for d in report.dropped:
            if "aimed at the AI" in d["why"]:
                app.state.security_log.write("news " + ("replay" if report.recorded else "check"), 200, f"an article was blocked: {d['why']} ({d['url']})")

    def run_check():
        if not busy.acquire(blocking=False):
            return None
        try:
            report = engine.check()
            news_store.set_state("last_report", report.__dict__)
            note_blocked(report)
            return report
        except Exception as exc:  # the loop must never die, and never be silent
            engine.log.write("news", "news-check", "failed", error=f"{type(exc).__name__}: {exc}")
            return False
        finally:
            busy.release()

    if loop:
        def forever():
            while not stop.is_set():
                run_check()
                stop.wait(interval * 60)

        threading.Thread(target=forever, name="news-check", daemon=True).start()

    @app.get("/api/news/status")
    def news_status():
        health = news_store.health()
        failing = [h["source_id"] for h in health if h["failures_in_a_row"] >= fail_limit]
        if client_factory is None:
            state, message = "paused", "News check paused: it needs the live AI connection."
        elif failing:
            state, message = "partly_paused", "News check partly paused: some sources keep failing."
        else:
            state, message = "running", f"News checked every {interval:g} minutes."
        return json_response({"state": state, "message": message, "interval_min": interval, "last_check": news_store.state("last_check"),
                              "failing_sources": failing, "sources": len(engine.sources), "health": health})

    @app.get("/api/news/notices")
    def news_notices(borrower_id: str | None = None, loan_id: str | None = None):
        return json_response({"notices": news_store.notices(borrower_id, loan_id)})

    @app.post("/api/news/notices/{notice_id}/dismiss")
    def dismiss_notice(notice_id: str):
        if not news_store.dismiss(notice_id):
            raise HTTPException(404, f"there is no notice {notice_id}")
        return json_response({"dismissed": notice_id})

    @app.post("/api/news/check")
    def check_now(request: Request):
        """Run one check now (for testing on the day); the loop keeps its own schedule."""
        if client_factory is None:
            raise HTTPException(409, "the news check needs the live AI connection")
        within_limit("news", request)
        report = run_check()
        if report is None:
            raise HTTPException(409, "a news check is already running")
        if report is False:
            raise HTTPException(500, "the news check failed; the reason is in the run log")
        return json_response(report.__dict__)

    @app.post("/api/news/replay")
    def replay(body: ReplayIn, request: Request):
        """Replay the recorded news through the same steps (the Expo fallback). Everything it leaves is marked 'recorded news'."""
        within_limit("news", request)
        if not busy.acquire(blocking=False):
            raise HTTPException(409, "a news check is already running")
        try:
            report = engine.replay(include_planted=body.planted)
            note_blocked(report)
        finally:
            busy.release()
        return json_response(report.__dict__)

    return engine
