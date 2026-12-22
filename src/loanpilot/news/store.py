"""The news engine's run state, in the app's SQLite file (separate tables): seen URLs, the last copy of each page, each source's
published figures, the moves applied, the notices and each source's health. On the hosted backend (LOANPILOT_DATABASE_URL set) the same
tables are kept in Postgres, next to the cases (`PgNewsStore`, D-069): its disk is wiped at every restart, and a news engine that forgot
what it had read would read the same articles again, open the same cases again and spend the AI's requests again.

This is run state, which the tool registry allows (D-041): nothing here changes the frozen data or the world.
"""

import json
import os
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS news_seen (url TEXT PRIMARY KEY, source_id TEXT NOT NULL, seen_at TEXT NOT NULL, outcome TEXT NOT NULL, recorded INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS news_page_copy (source_id TEXT PRIMARY KEY, blocks TEXT NOT NULL, saved_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS news_figures (source_id TEXT NOT NULL, target TEXT NOT NULL, rate_pct TEXT NOT NULL, published TEXT NOT NULL, url TEXT NOT NULL,
                                         recorded INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS news_moves (move_id TEXT PRIMARY KEY, target TEXT NOT NULL, delta_pct TEXT NOT NULL, published TEXT NOT NULL, tier INTEGER NOT NULL,
                                       source_id TEXT NOT NULL, url TEXT NOT NULL, quote TEXT NOT NULL, applied_at TEXT NOT NULL, recorded INTEGER NOT NULL DEFAULT 0,
                                       body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS news_notices (notice_id TEXT PRIMARY KEY, borrower_id TEXT NOT NULL, loan_id TEXT NOT NULL, case_id TEXT, created_at TEXT NOT NULL,
                                         recorded INTEGER NOT NULL DEFAULT 0, dismissed INTEGER NOT NULL DEFAULT 0, body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS news_health (source_id TEXT PRIMARY KEY, failures_in_a_row INTEGER NOT NULL, last_error TEXT, last_ok TEXT, last_try TEXT);
CREATE TABLE IF NOT EXISTS news_state (key TEXT PRIMARY KEY, value TEXT NOT NULL);
"""


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _iso(d: datetime) -> str:
    return d.astimezone(timezone.utc).isoformat()


class NewsStore:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        with self._conn() as c:
            c.executescript(SCHEMA)

    def _conn(self) -> sqlite3.Connection:
        c = sqlite3.connect(self.path, timeout=30)
        c.row_factory = sqlite3.Row
        return c

    def _run(self, sql: str, args: tuple = ()) -> list[sqlite3.Row]:
        with self._lock, self._conn() as c:
            return c.execute(sql, args).fetchall()

    # ---------------------------------------------------------------- seen URLs
    def seen(self, url: str) -> bool:
        return bool(self._run("SELECT 1 FROM news_seen WHERE url = ?", (url,)))

    def mark_seen(self, url: str, source_id: str, outcome: str, recorded: bool = False) -> None:
        self._run("INSERT OR REPLACE INTO news_seen (url, source_id, seen_at, outcome, recorded) VALUES (?, ?, ?, ?, ?)", (url, source_id, _iso(now_utc()), outcome, int(recorded)))

    def outcomes(self, limit: int = 50) -> list[dict]:
        return [dict(r) for r in self._run("SELECT * FROM news_seen ORDER BY seen_at DESC LIMIT ?", (limit,))]

    # ---------------------------------------------------------------- pages
    def page_copy(self, source_id: str) -> list[str] | None:
        rows = self._run("SELECT blocks FROM news_page_copy WHERE source_id = ?", (source_id,))
        return json.loads(rows[0]["blocks"]) if rows else None

    def save_page_copy(self, source_id: str, blocks: list[str]) -> None:
        self._run("INSERT OR REPLACE INTO news_page_copy (source_id, blocks, saved_at) VALUES (?, ?, ?)", (source_id, json.dumps(blocks), _iso(now_utc())))

    # ---------------------------------------------------------------- published figures (for an absolute rate)
    def previous_figure(self, source_id: str, target: str, before: datetime, recorded: bool) -> Decimal | None:
        rows = self._run("SELECT rate_pct FROM news_figures WHERE source_id = ? AND target = ? AND published < ? AND recorded = ? ORDER BY published DESC LIMIT 1",
                         (source_id, target, _iso(before), int(recorded)))
        return Decimal(rows[0]["rate_pct"]) if rows else None

    def save_figure(self, source_id: str, target: str, rate_pct: Decimal, published: datetime, url: str, recorded: bool) -> None:
        self._run("INSERT INTO news_figures VALUES (?, ?, ?, ?, ?, ?)", (source_id, target, str(rate_pct), _iso(published), url, int(recorded)))

    # ---------------------------------------------------------------- moves applied
    def save_move(self, move: dict, recorded: bool) -> str:
        move_id = "NM-" + uuid.uuid4().hex[:10]
        self._run("INSERT INTO news_moves VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                  (move_id, move["target"], str(move["delta_pct"]), move["published"], move["tier"], move["source_id"], move["url"], move["quote"],
                   _iso(now_utc()), int(recorded), json.dumps(move, default=str)))
        return move_id

    def moves_since(self, since: datetime, recorded: bool) -> list[dict]:
        rows = self._run("SELECT body, move_id FROM news_moves WHERE published >= ? AND recorded = ? ORDER BY published", (_iso(since), int(recorded)))
        return [{**json.loads(r["body"]), "move_id": r["move_id"]} for r in rows]

    # ---------------------------------------------------------------- notices
    def add_notice(self, body: dict, recorded: bool) -> str:
        notice_id = "NN-" + uuid.uuid4().hex[:10]
        self._run("INSERT INTO news_notices VALUES (?, ?, ?, ?, ?, ?, 0, ?)",
                  (notice_id, body["borrower_id"], body["loan_id"], body.get("case_id"), _iso(now_utc()), int(recorded), json.dumps(body, default=str)))
        return notice_id

    def notices(self, borrower_id: str | None = None, loan_id: str | None = None, include_dismissed: bool = False) -> list[dict]:
        sql, args = "SELECT * FROM news_notices WHERE 1 = 1", []
        if borrower_id:
            sql, args = sql + " AND borrower_id = ?", args + [borrower_id]
        if loan_id:
            sql, args = sql + " AND loan_id = ?", args + [loan_id]
        if not include_dismissed:
            sql += " AND dismissed = 0"
        rows = self._run(sql + " ORDER BY created_at DESC", tuple(args))
        return [{**json.loads(r["body"]), "notice_id": r["notice_id"], "created_at": r["created_at"], "recorded": bool(r["recorded"])} for r in rows]

    def dismiss(self, notice_id: str) -> bool:
        with self._lock, self._conn() as c:
            return c.execute("UPDATE news_notices SET dismissed = 1 WHERE notice_id = ?", (notice_id,)).rowcount == 1

    def clear_recorded(self) -> None:
        """Before a replay of the recorded news: forget what the last replay left, so the demo can be shown again. Live state is untouched."""
        for table in ("news_seen", "news_figures", "news_moves", "news_notices"):
            self._run(f"DELETE FROM {table} WHERE recorded = 1")

    # ---------------------------------------------------------------- source health
    def source_ok(self, source_id: str) -> None:
        t = _iso(now_utc())
        self._run("INSERT INTO news_health VALUES (?, 0, NULL, ?, ?) ON CONFLICT(source_id) DO UPDATE SET failures_in_a_row = 0, last_error = NULL, last_ok = ?, last_try = ?",
                  (source_id, t, t, t, t))

    def source_failed(self, source_id: str, error: str) -> int:
        t = _iso(now_utc())
        self._run("INSERT INTO news_health VALUES (?, 1, ?, NULL, ?) ON CONFLICT(source_id) DO UPDATE SET failures_in_a_row = news_health.failures_in_a_row + 1, last_error = ?, last_try = ?",
                  (source_id, error, t, error, t))
        return self._run("SELECT failures_in_a_row FROM news_health WHERE source_id = ?", (source_id,))[0]["failures_in_a_row"]

    def health(self) -> list[dict]:
        return [dict(r) for r in self._run("SELECT * FROM news_health ORDER BY source_id")]

    # ---------------------------------------------------------------- small state
    def set_state(self, key: str, value) -> None:
        self._run("INSERT OR REPLACE INTO news_state (key, value) VALUES (?, ?)", (key, json.dumps(value, default=str)))

    def state(self, key: str, default=None):
        rows = self._run("SELECT value FROM news_state WHERE key = ?", (key,))
        return json.loads(rows[0]["value"]) if rows else default


class PgNewsStore(NewsStore):
    """NewsStore's methods, on the Postgres database the cases use (Supabase on the hosted backend), in the private `loanpilot` schema."""

    def __init__(self, url: str):  # noqa: D107 - no call to NewsStore.__init__: there is no file to open
        from ..workflow.postgres_store import PgConnection

        self.path = "postgres"
        self._lock = threading.Lock()
        self._db = PgConnection(url)
        with self._lock:
            self._db.executescript(SCHEMA)

    def _run(self, sql: str, args: tuple = ()) -> list:
        with self._lock:
            return self._db.execute(sql, args).fetchall()

    def dismiss(self, notice_id: str) -> bool:
        with self._lock:
            return self._db.execute("UPDATE news_notices SET dismissed = 1 WHERE notice_id = ?", (notice_id,)).rowcount == 1


def open_news_store(data_dir: str | Path, url: str | None = None) -> NewsStore:
    """Postgres when a database is configured (LOANPILOT_DATABASE_URL, as for the cases: `open_store`), else the app's SQLite file."""
    url = url if url is not None else os.environ.get("LOANPILOT_DATABASE_URL")
    return PgNewsStore(url) if url else NewsStore(Path(data_dir) / "loanpilot.db")
