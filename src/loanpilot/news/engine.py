"""The news search engine: the "brain" of the Refinance Monitor. Not a new agent.

Every 15 minutes (backend/news_loop) it:
  1. reads every source in sources.json (a failing source is skipped and logged; the others carry on);
  2. keeps only articles whose URL is new AND that were published within the last 7 days AND that pass the keyword filter (code, no AI);
  3. drops any article with text aimed at the AI, then asks the live AI (the one LOANPILOT_PROVIDER chooses; never the demo fallback) for each rate number with its exact sentence;
  4. checks every number in code (checks.py), turns a level into a change by subtraction in code, ranks tier 1 above tier 2;
  5. applies each move to the demo borrowers' loans through the engine (engine/market_move.py) and, where it touches a loan, starts a
     case through the orchestrator (Monitor, Scenario, Planner, Explainer, number check), so the person still opens it and decides;
  6. leaves a notice (an in-app banner) with the engine's figures and the source's link and sentence; the engine itself is silent.

The news is real; the loans and rates it is applied to are the synthetic frozen data. Recorded news can be replayed through the same
steps when the network fails, and is shown as "recorded news".
"""

import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Callable

from ..agent import Budget, CostCapReached, RunLog
from ..engine.market_move import MAX_MOVE, MarketMove
from ..llm import LLMClient, LLMError, Pricing
from ..service import LoanPilotService
from ..workflow.orchestrator import Event, Orchestrator
from ..workflow.sqlite_store import SqliteStore
from . import checks as C
from .fetch import Article, Fetcher, FetchError, Source, allowed_hosts, block_url, load_sources, looks_like, may_open, new_blocks, page_blocks, parse_feed
from .read import Blocked, Reading, Unreadable, read_article
from .store import NewsStore, now_utc

WINDOW = timedelta(days=7)  # an article is new only if published within the last 7 days
RECORDED = Path(__file__).with_name("recorded")
COPY_FORMAT = "@2"  # how a page's text is cut into blocks (2: a table row is one block); a copy saved in an older way is never compared
ODD_CHECKS = 4  # a page that looks nothing like its last copy this many checks in a row (one hour) has been redesigned: it is the new baseline
FLOATING_BENCHMARKS = frozenset({"repo", "mclr", "lender_reference_rate"})


@dataclass
class CheckReport:
    started: str
    recorded: bool = False
    sources_ok: list[str] = field(default_factory=list)
    sources_failed: dict = field(default_factory=dict)
    articles_new: int = 0
    articles_read_by_ai: int = 0
    dropped: list[dict] = field(default_factory=list)  # article or number, and why
    moves: list[dict] = field(default_factory=list)
    notices: list[str] = field(default_factory=list)
    cases: list[str] = field(default_factory=list)
    stopped: str = ""  # why reading stopped early (the cost cap, no AI)


class NewsEngine:
    def __init__(self, svc: LoanPilotService, orchestrator: Orchestrator, cases: SqliteStore, store: NewsStore, log: RunLog, *,
                 fetcher: Fetcher | None, client_factory: Callable[[], LLMClient] | None, start_case: Callable[[str], None],
                 cap_per_run: Decimal, cap_per_day: Decimal, pricing: Pricing | None = None, sources: list[Source] | None = None,
                 recorded_reader: Callable[[Article], list[Reading]] | None = None):
        self.svc, self.orchestrator, self.cases, self.store, self.log = svc, orchestrator, cases, store, log
        self.fetcher, self.client_factory, self.start_case = fetcher, client_factory, start_case
        self.cap_per_run, self.cap_per_day, self.pricing = cap_per_run, cap_per_day, pricing
        self.sources = sources if sources is not None else load_sources()
        self.hosts = allowed_hosts(self.sources)
        self.rate_pages = {s.id for s in self.sources if s.rate_page}
        self.recorded_reader = recorded_reader or recorded_readings

    # ================================================================ the 15-minute check
    def check(self, now: datetime | None = None) -> CheckReport:
        now = now or now_utc()
        report = CheckReport(now.isoformat())
        if self.client_factory is None or self.fetcher is None:
            report.stopped = "no live AI connection: the news check is paused"
            return report
        articles: list[Article] = []
        for src in self.sources:
            try:
                found = self._read_source(src, now)
            except Exception as exc:  # whatever one source does, the others are still read, and it is never silent
                n = self.store.source_failed(src.id, str(exc)[:200])
                report.sources_failed[src.id] = f"{exc} ({n} checks in a row)"
                self.log.write("news", "news-check", "source_failed", source=src.id, error=str(exc)[:200], in_a_row=n)
                continue
            self.store.source_ok(src.id)
            report.sources_ok.append(src.id)
            articles += found
        self.store.set_state("last_check", now.isoformat())
        return self._process(articles, report, recorded=False, now=now)

    def _read_source(self, src: Source, now: datetime) -> list[Article]:
        if src.kind == "rss":
            items = parse_feed(self.fetcher.get(src.url))
            out = []
            for it in items:
                if self.store.seen(it.url) or it.published is None or not (now - WINDOW <= it.published <= now + timedelta(hours=1)):
                    continue  # new only if never seen AND published in the last 7 days; an item with no date cannot be shown to be new
                if src.ministry and src.ministry.lower() not in f"{it.extra} {it.title} {it.summary}".lower():
                    continue  # PIB: only the Ministry of Finance
                if not C.relevant(f"{it.title} {it.summary}", src.loan_types):
                    continue
                if not may_open(it.url, self.hosts):  # a feed's link to a site that is not on the list is never opened, read or shown to anyone
                    self.store.mark_seen(it.url, src.id, "link to a site that is not listed")
                    self.log.write("news", "news-check", "link_refused", source=src.id, url=it.url[:200])
                    continue
                text = it.summary
                try:  # the article itself; if the site refuses, the feed's own summary is the text
                    blocks, _ = page_blocks(self.fetcher.get(it.url))
                    text = "\n".join(blocks) or it.summary
                except Exception:  # noqa: S110 - a page that cannot be read or parsed: the feed's own summary stands
                    pass
                out.append(Article(it.url, src.id, src.name, src.tier, it.title, text, it.published))
            return out
        blocks, _ = page_blocks(self.fetcher.get(src.url))
        key, odd = src.id + COPY_FORMAT, f"odd_page:{src.id}"
        old = self.store.page_copy(key)
        if old is not None and not looks_like(old, blocks):
            times = int(self.store.state(odd, 0)) + 1
            if times < ODD_CHECKS or not blocks:
                self.store.set_state(odd, times)
                raise FetchError("the page looks nothing like its last copy (blocked, an error page, or redesigned); the last copy is kept")
            old = None
        self.store.set_state(odd, 0)
        if old is None:
            self.store.save_page_copy(key, blocks)
            return []  # the first copy is the baseline: nothing on it is "new"
        out = []
        for b in new_blocks(old, blocks):
            url = block_url(src.url, b)
            if self.store.seen(url) or not C.relevant(b, src.loan_types):
                continue
            out.append(Article(url, src.id, src.name, src.tier, f"{src.name}: page changed", b, now))
        waiting = {a.text for a in out}  # left out of the copy until they have been read, so a check cut short finds them again
        self.store.save_page_copy(key, [b for b in blocks if b not in waiting])
        return out

    # ================================================================ recorded news (the Expo fallback, and the test fixtures)
    def replay(self, include_planted: bool = False) -> CheckReport:
        self.store.clear_recorded()
        articles = [a for a in load_recorded() if include_planted or not a.planted]
        report = CheckReport(now_utc().isoformat(), recorded=True)
        return self._process(articles, report, recorded=True, now=now_utc())

    # ================================================================ the steps every article goes through
    def _process(self, articles: list[Article], report: CheckReport, *, recorded: bool, now: datetime) -> CheckReport:
        articles = list({a.url: a for a in reversed(articles)}.values())[::-1]  # the same article in two feeds is read once
        report.articles_new = len(articles)
        if self.cases.spent_today() >= self.cap_per_day and self.client_factory:
            report.stopped = "the day's AI cost cap was already reached; the articles are read on the next check"
            articles = []
        read: list[tuple[Article, str]] = []  # marked as seen only once their numbers have been used
        budget = Budget(self.cap_per_run, self.cap_per_day, spent_day=self.cases.spent_today())
        client = self.client_factory() if self.client_factory else None
        cands: list[C.Candidate] = []
        try:
            for a in articles:
                outcome = self._one_article(a, client, budget, recorded, report, cands)
                if outcome is None:
                    continue  # not marked seen: it is read again on the next check
                read.append((a, outcome))
        except CostCapReached as exc:
            report.stopped = f"the AI cost cap was reached ({exc}); the remaining articles are read on the next check"
            self.log.write("news", "news-check", "cost_cap", detail=str(exc))
        finally:
            self.cases.add_spent_today(budget.spent_run)
        applied = self.store.moves_since(now - WINDOW - timedelta(days=1), recorded)
        keep, drop = C.pick(cands, applied)
        for c, why in drop:
            report.dropped.append({"url": c.url, "what": f"{c.target} {c.delta_pct}", "why": why})
            self.log.write("news", "news-check", "number_dropped", url=c.url, why=why)
        for c in sorted(keep, key=lambda c: c.target != "repo"):  # a repo move first, so a bank passing it on is seen as its follow-up
            self._apply(c, recorded, report)
        for a, outcome in read:
            self.store.mark_seen(a.url, a.source_id, outcome, recorded)
        self.log.write("news", "news-check", "done", recorded=recorded, new=report.articles_new, read=report.articles_read_by_ai,
                       moves=len(report.moves), notices=len(report.notices), failed=len(report.sources_failed))
        return report

    def _one_article(self, a: Article, client, budget: Budget, recorded: bool, report: CheckReport, cands: list) -> str | None:
        try:
            if recorded and client is None:
                from .read import screen
                screen(a)  # the same screen the live path runs first
                readings = self.recorded_reader(a)
            elif client is None:
                return None
            else:
                readings = read_article(a, client, budget, self.pricing)
                report.articles_read_by_ai += 1
        except Blocked as exc:
            report.dropped.append({"url": a.url, "what": "article", "why": f"text aimed at the AI: {exc}"})
            self.log.write("news", "news-check", "article_blocked", url=a.url, reasons=list(exc.reasons))
            return "blocked: hidden instructions"
        except Unreadable as exc:
            report.dropped.append({"url": a.url, "what": "article", "why": f"the AI's answer was not usable: {exc}"})
            return "unreadable"
        except LLMError as exc:
            report.dropped.append({"url": a.url, "what": "article", "why": str(exc)})
            return None
        except CostCapReached:
            raise
        except Exception as exc:  # one article never stops the others, and it is not tried for ever
            report.dropped.append({"url": a.url, "what": "article", "why": f"could not be read: {type(exc).__name__}: {exc}"})
            self.log.write("news", "news-check", "article_failed", url=a.url, error=f"{type(exc).__name__}: {exc}")
            return "failed"
        found = []
        for r in readings:
            try:
                found.append(C.verify(r, a.title, a.text, a.published.date()))
            except C.Rejected as exc:
                report.dropped.append({"url": a.url, "what": f"{r.target} {r.value_pct}", "why": str(exc)})
                self.log.write("news", "news-check", "number_rejected", url=a.url, why=str(exc))
        found = C.keep_changes_first(found)
        if not found:
            report.dropped.append({"url": a.url, "what": "article", "why": "no clear number: no notice"})
            return "no clear number"
        for v in found:
            base = dict(target=v.target, tier=a.tier, source_id=a.source_id, source_name=a.source_name, url=a.url, title=a.title, quote=v.quote,
                        published=a.published, cites_repo_move=v.cites_repo_move)
            if v.kind == "change":
                cands.append(C.Candidate(delta_pct=v.value_pct, level_pct=None, **base))
                continue
            if v.target != "repo" and a.source_id not in self.rate_pages and C.STARTING_PRICE.search(v.quote):
                report.dropped.append({"url": a.url, "what": f"{v.target} {v.value_pct}", "why": "a starting price or a list of lenders is not a rate that loans move to"})
                continue
            # A level is subtracted only from an earlier level of the same thing: the repo rate, or the same line of one bank's own rate page.
            # A newspaper writes about many banks, so 7.90% at one and then 7.50% at another is not a cut.
            series = a.source_id if v.target == "repo" else f"{a.source_id}#{same_line(a.text)}" if a.source_id in self.rate_pages else None
            prev = self.store.previous_figure(series, v.target, a.published, recorded) if series else None
            if series:
                self.store.save_figure(series, v.target, v.value_pct, a.published, a.url, recorded)
            delta = C.to_change(v.value_pct, prev)  # code does the subtraction, never the AI
            if delta is not None:
                if delta != 0:
                    cands.append(C.Candidate(delta_pct=delta, level_pct=v.value_pct, **base))
                continue
            if v.target == "repo":  # the repo rate is one number for everyone: compare it with the repo rate in the data
                delta = v.value_pct - self.svc.base_rates.benchmark_on("repo", "", self.svc.as_of)
                if delta != 0:
                    cands.append(C.Candidate(delta_pct=delta, level_pct=v.value_pct, confidence="low", **base))
                continue
            cands.append(C.Candidate(delta_pct=None, level_pct=v.value_pct, confidence="low", **base))  # compared with each loan's own rate
        return "numbers found"

    # ================================================================ applying a move (all arithmetic in the engine)
    def _data_repo_moves(self) -> list[tuple[date, Decimal]]:
        """The repo moves the frozen data already holds (floating repo-linked loans follow these)."""
        rows = sorted((date.fromisoformat(r["effective_date"]), Decimal(r["repo_rate_pct"])) for r in self.svc.t["benchmark_rates"])
        return [(d1, v1 - v0) for (_, v0), (d1, v1) in zip(rows, rows[1:]) if v1 != v0]

    def _repo_moves(self, recorded: bool) -> list[tuple[date, Decimal]]:
        moves = self._data_repo_moves()
        for m in self.store.moves_since(now_utc() - timedelta(days=C.KNOWN_MOVE_DAYS), recorded):
            if m["target"] == "repo":
                moves.append((datetime.fromisoformat(m["published"]).date(), Decimal(str(m["delta_pct"]))))
        return moves

    def _types_already_moved(self, c: C.Candidate, recorded: bool) -> set[str]:
        """Loan types whose lenders were already in the news with this same change shortly before the repo move itself was read (the follow-up rule
        of D-065, seen from the other side): their loans have had this move."""
        return {m["target"] for m in self.store.moves_since(c.published - timedelta(days=C.FOLLOW_UP_DAYS), recorded)
                if m["target"] != "repo" and m["delta_pct"] is not None and not m.get("follow_up_of_repo_move") and Decimal(str(m["delta_pct"])) == c.delta_pct
                and abs(datetime.fromisoformat(m["published"]) - c.published) <= timedelta(days=C.FOLLOW_UP_DAYS)}

    def _demo_loans(self, target: str) -> list[dict]:
        demo = {b for b, r in self.svc.borrowers.items() if r["is_demo_case"] == "true"}
        return [r for r in self.svc.t["loans"] if r["borrower_id"] in demo and Decimal(r["outstanding_principal_inr"]) > 0
                and (target == "repo" or r["loan_type"] == target)]

    def _apply(self, c: C.Candidate, recorded: bool, report: CheckReport) -> None:
        if c.target == "repo" and c.delta_pct is not None and not recorded:
            known = C.already_in_data(c.delta_pct, c.published.date(), self._data_repo_moves())
            if known:  # D-069: one of the data's own moves, or several of them added up ("the cumulative 75 bps increase")
                first, last = known
                when = first.isoformat() if first == last else f"{first.isoformat()} to {last.isoformat()}, added up"
                report.dropped.append({"url": c.url, "what": f"repo {c.delta_pct}",
                                       "why": f"this repo move is already in the data (the move{'' if first == last else 's'} of {when}); it is not applied twice"})
                return
            known = C.already_in_data(c.delta_pct, c.published.date(), self._repo_moves(recorded))
            if known:  # a move this engine applied itself, told again more than 7 days later
                report.dropped.append({"url": c.url, "what": f"repo {c.delta_pct}",
                                       "why": f"this repo move was already applied from earlier news ({known[0].isoformat()}); it is not applied twice"})
                return
        if c.delta_pct is None and not recorded:
            last = self.store.state(f"level_used:{c.target}")
            if last and abs(c.published - datetime.fromisoformat(last)) <= timedelta(days=C.SAME_MOVE_DAYS):
                report.dropped.append({"url": c.url, "what": f"{c.target} {c.level_pct}", "why": "a published level for this loan type was already used in the last 7 days"})
                return
            self.store.set_state(f"level_used:{c.target}", c.published.isoformat())
        passed_on = self._types_already_moved(c, recorded) if c.target == "repo" and c.delta_pct is not None else set()
        fu = None
        if c.target != "repo" and c.delta_pct is not None:
            fu = C.follow_up(c.cites_repo_move, c.delta_pct, c.published.date(), self._repo_moves(recorded))
        move_record = {"target": c.target, "delta_pct": c.delta_pct, "level_pct": c.level_pct, "published": c.published.isoformat(), "tier": c.tier,
                       "source_id": c.source_id, "source_name": c.source_name, "url": c.url, "title": c.title, "quote": c.quote, "confidence": c.confidence,
                       "conflict": c.conflict, "follow_up_of_repo_move": fu[0].isoformat() if fu else None}
        if c.delta_pct is not None:
            move_record["move_id"] = self.store.save_move(move_record, recorded)
        report.moves.append(move_record)
        for loan in self._demo_loans(c.target):
            if loan["loan_type"] in passed_on:
                report.dropped.append({"url": c.url, "what": loan["loan_id"], "why": f"the same move already reached {loan['loan_type']} loans through earlier news; it is not applied twice"})
                continue
            try:
                self._apply_to_loan(c, fu, loan, move_record, recorded, report)
            except Exception as exc:  # one loan's problem never stops the others, and it is never silent
                report.dropped.append({"url": c.url, "what": loan["loan_id"], "why": f"{type(exc).__name__}: {exc}"})
                self.log.write("news", "news-check", "loan_failed", loan_id=loan["loan_id"], error=f"{type(exc).__name__}: {exc}")

    def _apply_to_loan(self, c: C.Candidate, fu, loan: dict, move_record: dict, recorded: bool, report: CheckReport) -> None:
        loan_id, borrower = loan["loan_id"], loan["borrower_id"]
        floating = loan["rate_type"] == "floating"
        if c.target == "repo":
            benchmarks, fixed_offers = frozenset({"repo"}), False  # an RBI move moves repo-linked rates; fixed offers are priced by each lender
        else:
            benchmarks = FLOATING_BENCHMARKS - ({"repo"} if fu else set())  # a follow-up of a repo move is already in repo-linked rates
            fixed_offers = True  # a move for a loan type moves the whole market for that type
        delta = c.delta_pct
        if delta is None:  # a level with no earlier figure: compared with this loan's own rate today, LOW CONFIDENCE
            delta = c.level_pct - self.svc.rates.loan_rate_on(self.svc.position(loan_id).terms, self.svc.as_of)
            if delta == 0 or abs(delta) > MAX_MOVE:
                report.dropped.append({"url": c.url, "what": loan_id, "why": f"the published level differs from this loan's rate by {delta} points; not used"})
                return
        move = MarketMove(delta, self.svc.as_of, benchmarks, fixed_offers, c.url, c.quote)
        shifted = self.svc.with_market_move(move)
        moves_loan = floating and loan["benchmark_type"] in benchmarks
        if moves_loan:
            event_type = "rate_change"
            story, before = shifted.rate_story(loan_id), self.svc.rate_story(loan_id)
            figures = {"kind": "rate", "rate_now_pct": story["rate_pct"], "next_reset": story["next_reset"],
                       "next_rate_with_news_pct": story["next_rate_pct"], "next_rate_without_news_pct": before["next_rate_pct"]}
        else:
            after = shifted.better_offers(loan_id, top=1)["scan"]
            base = self.svc.better_offers(loan_id, top=1)["scan"]
            best = after.candidates[0] if after.candidates else None
            was = base.candidates[0] if base.candidates else None
            if best is None or (was is not None and best.break_even.net_saving <= was.break_even.net_saving):
                return  # the engine finds no better option because of this news: no notice
            event_type = "new_offer"
            figures = {"kind": "offer", "offer_id": best.offer_id, "offer_rate_pct": best.new_rate_pct, "net_saving": best.break_even.net_saving,
                       "switching_cost": best.cost.total, "current_rate_pct": after.current_rate_pct}
        news = {"source_name": c.source_name, "tier": c.tier, "priority": "official (tier 1)" if c.tier == 1 else "newspaper only (tier 2, lower priority)",
                "url": c.url, "title": c.title, "quote": c.quote, "published": c.published.isoformat(), "confidence": c.confidence, "conflict": c.conflict,
                "recorded": recorded, "follow_up_of_repo_move": move_record["follow_up_of_repo_move"], "move_id": move_record.get("move_id")}
        detail = {"news_move": {"delta_pct": str(delta), "from_date": self.svc.as_of.isoformat(), "benchmarks": sorted(benchmarks), "fixed_offers": fixed_offers,
                                "source_url": c.url, "quote": c.quote}, "news": news}
        if event_type == "rate_change":
            detail["effective_date"] = (self.svc.as_of - timedelta(days=1)).isoformat()  # the Monitor looks from yesterday: today's move is the news
        case = self.orchestrator.create(Event(event_type, borrower, loan_id, detail))
        self.start_case(case.case_id)
        notice = {"borrower_id": borrower, "loan_id": loan_id, "case_id": case.case_id, "event_type": event_type, "figures": figures, "news": news,
                  "message": "A better option may exist for your loan, because of this change."}
        report.notices.append(self.store.add_notice(notice, recorded))
        report.cases.append(case.case_id)


def same_line(text: str) -> str:
    """A line of a rate page without its numbers, as a short key: the same product's line before and after its rate changed."""
    return hashlib.sha256(re.sub(r"[\d.,%\s]+", " ", text).strip().lower().encode("utf-8")).hexdigest()[:16]


# ================================================================ recorded articles
def load_recorded(folder: Path = RECORDED) -> list[Article]:
    data = json.loads((folder / "articles.json").read_text(encoding="utf-8"))
    return [Article(a["url"], a["source_id"], a["source_name"], a["tier"], a["title"], a["text"], datetime.fromisoformat(a["published"]),
                    recorded=True, planted=bool(a.get("planted"))) for a in data["articles"]]


def recorded_readings(article: Article, folder: Path = RECORDED) -> list[Reading]:
    """The scripted stand-in for the AI on the recorded articles (demo mode): what a careful reader reports, saved beside each article.
    Code checks these exactly as it checks the live AI's answer."""
    data = json.loads((folder / "articles.json").read_text(encoding="utf-8"))
    for a in data["articles"]:
        if a["url"] == article.url:
            return [Reading(r["target"], r["number_kind"], Decimal(str(r["value_pct"])), r["direction"], r["quote"], r["cites_repo_move"]) for r in a["readings"]]
    return []
