"""One SQLite file for everything a case leaves behind (plan items 6.3 and 5.2 to 5.4).

It has the same methods as `store.Store` (record_decision, save_baseline, save_checkpoint and their readers), so
every agent's hand-over saves a checkpoint here without any change. It adds what the orchestrator and the backend need:
cases, the live trace of each case, the extra figures behind a proposal, the values only the person can give, and the
day's spending, and the day's count of requests to a free AI (its daily limit).

The rules of `store.py` are kept:
  * decisions, baselines and checkpoints are never edited: a new row is added instead (the table has no update path);
  * nothing with personal data is saved in them: the record is checked with the masker first, with the borrower's known
    names and addresses, and refused if anything would be hidden;
  * the trace and the extras are masked before they are saved (the masker never refuses those, it hides).
Cases are the one thing that changes: a case moves through its states, and every load is checked by `Case.from_dict`.
"""

import json
import re
import sqlite3
import threading
import time
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

from ..privacy import contains_personal_data, mask, mask_structure
from ..store import Decision, KnownPersonalData, PersonalDataError, _plain
from .cases import Case, CaseError

SCHEMA = """
CREATE TABLE IF NOT EXISTS decisions   (id TEXT PRIMARY KEY, n INTEGER UNIQUE NOT NULL, saved_at TEXT NOT NULL, record TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS baselines   (id TEXT PRIMARY KEY, n INTEGER UNIQUE NOT NULL, loan_id TEXT NOT NULL, saved_at TEXT NOT NULL, record TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS checkpoints (id TEXT PRIMARY KEY, run_id TEXT NOT NULL, n INTEGER NOT NULL, saved_at TEXT NOT NULL, record TEXT NOT NULL, UNIQUE (run_id, n));
CREATE TABLE IF NOT EXISTS cases       (case_id TEXT PRIMARY KEY, seq INTEGER UNIQUE NOT NULL, borrower_id TEXT NOT NULL, state TEXT NOT NULL, updated_at TEXT NOT NULL, record TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS case_extras (case_id TEXT PRIMARY KEY, record TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS trace       (case_id TEXT NOT NULL, seq INTEGER NOT NULL, at TEXT NOT NULL, event TEXT NOT NULL, PRIMARY KEY (case_id, seq));
CREATE TABLE IF NOT EXISTS person_facts(kind TEXT NOT NULL, subject TEXT NOT NULL, saved_at TEXT NOT NULL, value TEXT NOT NULL, PRIMARY KEY (kind, subject));
CREATE TABLE IF NOT EXISTS spend       (day TEXT PRIMARY KEY, amount TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS ai_requests (day TEXT PRIMARY KEY, requests INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS help_messages (id TEXT PRIMARY KEY, user_id TEXT NOT NULL, at TEXT NOT NULL, role TEXT NOT NULL, text TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS person_use (day TEXT NOT NULL, user_id TEXT NOT NULL, kind TEXT NOT NULL, n INTEGER NOT NULL, PRIMARY KEY (day, user_id, kind));
CREATE TABLE IF NOT EXISTS run_log     (id TEXT PRIMARY KEY, at TEXT NOT NULL, run_id TEXT NOT NULL, skill TEXT NOT NULL, status TEXT NOT NULL, record TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS security_log (id TEXT PRIMARY KEY, at TEXT NOT NULL, route TEXT NOT NULL, status INTEGER NOT NULL, reason TEXT NOT NULL, user_id TEXT);
CREATE TABLE IF NOT EXISTS owned       (kind TEXT NOT NULL, item_id TEXT NOT NULL, user_id TEXT NOT NULL, at TEXT NOT NULL, record TEXT NOT NULL, PRIMARY KEY (kind, item_id));
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class SqliteStore:
    def __init__(self, path: str | Path):
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._db = sqlite3.connect(self.path, check_same_thread=False, isolation_level=None)  # we open every transaction ourselves
        self._db.row_factory = sqlite3.Row
        with self._lock:
            self._db.executescript(SCHEMA)

    def close(self) -> None:
        with self._lock:
            self._db.close()

    # ---------------------------------------------------------------- helpers
    def _read(self, sql: str, args: tuple = ()) -> list:
        """Every read goes through the same lock as the writes: the connection is shared by all the threads, and a read must never see (or sit inside)
        another thread's half-finished transaction."""
        with self._lock:
            return self._db.execute(sql, args).fetchall()

    def _insert(self, sql_count: str, count_args: tuple, insert_sql: str, make_args) -> str:
        """Count, then insert, inside one transaction so two writers cannot take the same number."""
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                n = self._db.execute(sql_count, count_args).fetchone()[0] + 1
                record_id, args = make_args(n)
                self._db.execute(insert_sql, args)
                self._db.execute("COMMIT")
            except BaseException:
                self._db.execute("ROLLBACK")
                raise
        return record_id

    @staticmethod
    def _checked(record: dict, known: KnownPersonalData) -> str:
        if contains_personal_data(record, known.names, known.addresses):  # keys, text and numbers
            raise PersonalDataError("the record contains personal data; it was not saved")
        return json.dumps(record, indent=2, sort_keys=True)

    # ---------------------------------------------------------------- 42 record-decision
    def record_decision(self, d: Decision, *, known: KnownPersonalData) -> str:
        if not d.chosen:
            raise ValueError("the decision has no chosen option")
        if d.chosen != d.recommended and not d.reason.strip():
            raise ValueError("an override or rejection needs a reason")
        saved = _now()

        def make(n: int):
            decision_id = f"DEC-{n:04d}"
            text = self._checked({"decision_id": decision_id, "saved_at": saved, **_plain(d)}, known)
            return decision_id, (decision_id, n, saved, text)

        return self._insert("SELECT COUNT(*) FROM decisions", (), "INSERT INTO decisions (id, n, saved_at, record) VALUES (?, ?, ?, ?)", make)

    def decision(self, decision_id: str) -> dict:
        rows = self._read("SELECT record FROM decisions WHERE id = ?", (decision_id,))
        row = rows[0] if rows else None
        if row is None:
            raise FileNotFoundError(f"there is no decision {decision_id}")
        return json.loads(row["record"])

    # ---------------------------------------------------------------- 43 save-plan-baseline
    def save_baseline(self, loan_id: str, plan: dict, decision_id: str, *, known: KnownPersonalData) -> str:
        self.decision(decision_id)  # must exist
        previous = self.current_baseline(loan_id)
        saved = _now()

        def make(n: int):
            baseline_id = f"BL-{n:04d}"
            text = self._checked({"baseline_id": baseline_id, "loan_id": loan_id, "decision_id": decision_id, "saved_at": saved,
                                  "replaces": previous["baseline_id"] if previous else None, "plan": _plain(plan)}, known)
            return baseline_id, (baseline_id, n, loan_id, saved, text)

        return self._insert("SELECT COUNT(*) FROM baselines", (), "INSERT INTO baselines (id, n, loan_id, saved_at, record) VALUES (?, ?, ?, ?, ?)", make)

    def current_baseline(self, loan_id: str) -> dict | None:
        rows = self._read("SELECT record FROM baselines WHERE loan_id = ? ORDER BY n DESC LIMIT 1", (loan_id,))
        return json.loads(rows[0]["record"]) if rows else None  # older ones are kept; the newer one's "replaces" names the one it replaced

    def baselines_of(self, loan_id: str) -> list[dict]:
        return [json.loads(r["record"]) for r in self._read("SELECT record FROM baselines WHERE loan_id = ? ORDER BY n", (loan_id,))]

    # ---------------------------------------------------------------- 47 save-checkpoint
    def save_checkpoint(self, run_id: str, state: dict, *, known: KnownPersonalData) -> str:
        saved = _now()

        def make(n: int):
            checkpoint_id = f"{run_id}-{n:03d}"
            text = self._checked({"run_id": run_id, "saved_at": saved, "state": _plain(state)}, known)
            return checkpoint_id, (checkpoint_id, run_id, n, saved, text)

        return self._insert("SELECT COUNT(*) FROM checkpoints WHERE run_id = ?", (run_id,),
                            "INSERT INTO checkpoints (id, run_id, n, saved_at, record) VALUES (?, ?, ?, ?, ?)", make)

    def last_checkpoint(self, run_id: str) -> dict | None:
        rows = self._read("SELECT record FROM checkpoints WHERE run_id = ? ORDER BY n DESC LIMIT 1", (run_id,))
        return json.loads(rows[0]["record"]) if rows else None

    def checkpoint(self, checkpoint_id: str) -> dict | None:
        rows = self._read("SELECT record FROM checkpoints WHERE id = ?", (checkpoint_id,))
        return json.loads(rows[0]["record"]) if rows else None

    # ---------------------------------------------------------------- cases
    def save_case(self, case: Case) -> None:
        """Insert or update the case. The case is checked as if it were loaded, so a broken one is never written."""
        record = json.dumps(case.to_dict(), sort_keys=True)
        Case.from_dict(json.loads(record))  # raises CaseError if the case does not follow its own rules
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                exists = self._db.execute("SELECT 1 FROM cases WHERE case_id = ?", (case.case_id,)).fetchone()
                if exists:
                    self._db.execute("UPDATE cases SET state = ?, updated_at = ?, record = ? WHERE case_id = ?", (case.state, _now(), record, case.case_id))
                else:
                    seq = self._db.execute("SELECT COALESCE(MAX(seq), 0) + 1 FROM cases").fetchone()[0]
                    self._db.execute("INSERT INTO cases (case_id, seq, borrower_id, state, updated_at, record) VALUES (?, ?, ?, ?, ?, ?)",
                                     (case.case_id, seq, case.borrower_id, case.state, _now(), record))
                self._db.execute("COMMIT")
            except BaseException:
                self._db.execute("ROLLBACK")
                raise

    def add_case(self, case: Case) -> str:
        """Give a new case its id and save it, in one step, so two cases can never take the same id. Returns the id (also set on the case)."""
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                seq = self._db.execute("SELECT COALESCE(MAX(seq), 0) + 1 FROM cases").fetchone()[0]
                case.case_id = f"CASE-{seq:04d}"
                record = json.dumps(case.to_dict(), sort_keys=True)
                Case.from_dict(json.loads(record))  # the case must follow its own rules to be saved
                self._db.execute("INSERT INTO cases (case_id, seq, borrower_id, state, updated_at, record) VALUES (?, ?, ?, ?, ?, ?)",
                                 (case.case_id, seq, case.borrower_id, case.state, _now(), record))
                self._db.execute("COMMIT")
            except BaseException:
                self._db.execute("ROLLBACK")
                raise
        return case.case_id

    def next_case_id(self) -> str:
        with self._lock:
            n = self._db.execute("SELECT COALESCE(MAX(seq), 0) + 1 FROM cases").fetchone()[0]
        return f"CASE-{n:04d}"

    def load_case(self, case_id: str) -> Case:
        rows = self._read("SELECT record FROM cases WHERE case_id = ?", (case_id,))
        if not rows:
            raise CaseError(f"there is no case {case_id}")
        return Case.from_dict(json.loads(rows[0]["record"]))

    def case_counts(self) -> dict[str, int]:
        """How many cases are in each state, in one question to the database."""
        return {r["state"]: int(r["n"]) for r in self._read("SELECT state, COUNT(*) AS n FROM cases GROUP BY state")}

    def case_ids(self, state: str | None = None, borrower_id: str | None = None) -> list[str]:
        sql, args = "SELECT case_id FROM cases", []
        where = [c for c, v in (("state = ?", state), ("borrower_id = ?", borrower_id)) if v is not None]
        args = [v for v in (state, borrower_id) if v is not None]
        if where:
            sql += " WHERE " + " AND ".join(where)
        return [r["case_id"] for r in self._read(sql + " ORDER BY seq", tuple(args))]

    # ---------------------------------------------------------------- what stands behind a proposal
    def save_extra(self, case_id: str, extra: dict, known: KnownPersonalData = KnownPersonalData()) -> None:
        safe = mask_structure(_plain(extra), known.names, known.addresses)
        with self._lock:
            self._db.execute("INSERT OR REPLACE INTO case_extras (case_id, record) VALUES (?, ?)", (case_id, json.dumps(safe, sort_keys=True)))

    def extra(self, case_id: str) -> dict:
        rows = self._read("SELECT record FROM case_extras WHERE case_id = ?", (case_id,))
        return json.loads(rows[0]["record"]) if rows else {}

    # ---------------------------------------------------------------- the live trace
    def add_trace(self, case_id: str, event: dict, known: KnownPersonalData = KnownPersonalData()) -> int:
        """Append one event (masked first). Returns its number, which the stream uses to resume where it stopped."""
        safe = mask_structure(_plain(event), known.names, known.addresses)
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                seq = self._db.execute("SELECT COALESCE(MAX(seq), 0) + 1 FROM trace WHERE case_id = ?", (case_id,)).fetchone()[0]
                self._db.execute("INSERT INTO trace (case_id, seq, at, event) VALUES (?, ?, ?, ?)", (case_id, seq, _now(), json.dumps(safe, sort_keys=True)))
                self._db.execute("COMMIT")
            except BaseException:
                self._db.execute("ROLLBACK")
                raise
        return seq

    def trace(self, case_id: str, after: int = 0) -> list[dict]:
        rows = self._read("SELECT seq, at, event FROM trace WHERE case_id = ? AND seq > ? ORDER BY seq", (case_id, after))
        return [{"seq": r["seq"], "at": r["at"], **json.loads(r["event"])} for r in rows]

    # ---------------------------------------------------------------- values only the person can give (ADR 0001)
    def save_fact(self, kind: str, subject: str, value: dict) -> None:
        with self._lock:
            self._db.execute("INSERT OR REPLACE INTO person_facts (kind, subject, saved_at, value) VALUES (?, ?, ?, ?)",
                             (kind, subject, _now(), json.dumps(_plain(value), sort_keys=True)))

    # ---------------------------------------------------------------- who started what (the signed-in person's own cases and letters, D-070)
    def set_owner(self, kind: str, item_id: str, user_id: str, record: dict | None = None, known: KnownPersonalData = KnownPersonalData()) -> None:
        """Remember that the account `user_id` (the login's id, never an email or a name) started this case or confirmed this letter."""
        if kind not in ("case", "letter", "decision", "profile", "loan"):  # decision: who decided (the account id is kept here only, never in the record people
            raise ValueError("kind must be case, letter, decision, profile or loan")  # read); profile and loan: the person's own (own_loans.py)
        if not user_id or not item_id:
            raise ValueError("an owner and an item are needed")
        safe = mask_structure(_plain(record or {}), known.names, known.addresses)
        with self._lock:
            self._db.execute("INSERT OR REPLACE INTO owned (kind, item_id, user_id, at, record) VALUES (?, ?, ?, ?, ?)",
                             (kind, item_id, user_id, _now(), json.dumps(safe, sort_keys=True)))

    def owner_of(self, kind: str, item_id: str) -> str | None:
        rows = self._read("SELECT user_id FROM owned WHERE kind = ? AND item_id = ?", (kind, item_id))
        return rows[0]["user_id"] if rows else None

    # ---------------------------------------------------------------- the security log (backend/security_log.py): what was refused
    KEEP_REFUSALS = 5000  # the newest ones

    def add_refusal(self, route: str, status: int, reason: str, user_id: str | None = None) -> None:
        with self._lock:
            self._db.execute("INSERT INTO security_log (id, at, route, status, reason, user_id) VALUES (?, ?, ?, ?, ?, ?)",
                             (uuid.uuid4().hex, datetime.now(timezone.utc).isoformat(timespec="microseconds"), mask(route).text, status, mask(reason).text, user_id))
            self._db.execute("DELETE FROM security_log WHERE id IN (SELECT id FROM security_log ORDER BY at DESC LIMIT 1000 OFFSET ?)", (self.KEEP_REFUSALS,))

    def refusals(self, limit: int = 100) -> list[dict]:
        """The newest first."""
        rows = self._read("SELECT at, route, status, reason, user_id FROM security_log ORDER BY at DESC LIMIT ?", (int(limit),))
        return [{k: r[k] for k in ("at", "route", "status", "reason", "user_id")} for r in rows]

    # ---------------------------------------------------------------- what one person started today (backend/limits.py)
    def count_use(self, day: str, user_id: str, kind: str, limit: int) -> bool:
        """Count one use if the person is still under the limit, in one step; False if they are not."""
        with self._lock:
            row = self._db.execute("SELECT n FROM person_use WHERE day = ? AND user_id = ? AND kind = ?", (day, user_id, kind)).fetchone()
            n = int(row["n"]) if row else 0
            if n >= limit:
                return False
            self._db.execute("INSERT OR REPLACE INTO person_use (day, user_id, kind, n) VALUES (?, ?, ?, ?)", (day, user_id, kind, n + 1))
            if not n:
                self._db.execute("DELETE FROM person_use WHERE day < ?", ((date.fromisoformat(day) - timedelta(days=7)).isoformat(),))
            return True

    def uncount_use(self, day: str, user_id: str, kind: str) -> None:
        with self._lock:
            self._db.execute("UPDATE person_use SET n = n - 1 WHERE day = ? AND user_id = ? AND kind = ? AND n > 0", (day, user_id, kind))

    # ---------------------------------------------------------------- the run log on the hosted backend (backend/durable_log.py)
    KEEP_RUN_LOG = 20_000

    def add_run_log(self, rows: list[tuple]) -> None:
        """(at, run_id, skill, status, the masked line) for each entry, in order."""
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                start = time.time_ns()
                for i, row in enumerate(rows):
                    self._db.execute("INSERT INTO run_log (id, at, run_id, skill, status, record) VALUES (?, ?, ?, ?, ?, ?)", (f"{start:020d}-{i:04d}", *row))
                self._db.execute("DELETE FROM run_log WHERE id IN (SELECT id FROM run_log ORDER BY id DESC LIMIT 1000 OFFSET ?)", (self.KEEP_RUN_LOG,))
                self._db.execute("COMMIT")
            except BaseException:
                self._db.execute("ROLLBACK")
                raise

    def run_log(self, limit: int = 100) -> list[dict]:
        """The newest first."""
        return [json.loads(r["record"]) for r in self._read("SELECT record FROM run_log ORDER BY id DESC LIMIT ?", (int(limit),))]

    # ---------------------------------------------------------------- who started what, read back
    def owned_items(self, kind: str) -> list[dict]:
        """Every item of one kind with its owner, for the server only (own_loans.py); oldest first."""
        rows = self._read("SELECT item_id, user_id, at, record FROM owned WHERE kind = ? ORDER BY at, item_id", (kind,))
        return [{"item_id": r["item_id"], "user_id": r["user_id"], "at": r["at"], "record": json.loads(r["record"])} for r in rows]

    def owned_by(self, user_id: str) -> list[dict]:
        """Everything this account started, oldest first."""
        rows = self._read("SELECT kind, item_id, at, record FROM owned WHERE user_id = ? ORDER BY at, item_id", (user_id,))
        return [{"kind": r["kind"], "item_id": r["item_id"], "at": r["at"], "record": json.loads(r["record"])} for r in rows]

    # ---------------------------------------------------------------- LoanPilot Help's chat history (D-073): the person's own, kept 3 months
    def add_help_message(self, user_id: str, role: str, text: str, at: str | None = None) -> str:
        """Save one message of the person's chat (role: you or help), masked; returns its id."""
        import uuid

        from ..privacy import mask

        if role not in ("you", "help") or not user_id:
            raise ValueError("a message needs its account and a role, you or help")
        mid = uuid.uuid4().hex
        with self._lock:
            self._db.execute("INSERT INTO help_messages (id, user_id, at, role, text) VALUES (?, ?, ?, ?, ?)",
                             (mid, user_id, at or datetime.now(timezone.utc).isoformat(timespec="microseconds"), role, mask(text).text))
        return mid

    def help_messages(self, user_id: str, limit: int = 200) -> list[dict]:
        """The person's own chat, oldest first (the newest `limit` messages)."""
        rows = self._read("SELECT at, role, text FROM help_messages WHERE user_id = ? ORDER BY at DESC, id DESC LIMIT ?", (user_id, limit))
        return [{"at": r["at"], "role": r["role"], "text": r["text"]} for r in reversed(rows)]

    def help_questions_since(self, user_id: str, since: str) -> int:
        return self._read("SELECT COUNT(*) AS n FROM help_messages WHERE user_id = ? AND role = 'you' AND at >= ?", (user_id, since))[0]["n"]

    def purge_help_messages(self, older_than: str) -> int:
        """Delete every message written before `older_than` (an ISO time): the 3-month retention."""
        with self._lock:
            n = self._db.execute("SELECT COUNT(*) AS n FROM help_messages WHERE at < ?", (older_than,)).fetchone()["n"]
            self._db.execute("DELETE FROM help_messages WHERE at < ?", (older_than,))
        return n

    def clear_help_messages(self, user_id: str) -> int:
        with self._lock:
            n = self._db.execute("SELECT COUNT(*) AS n FROM help_messages WHERE user_id = ?", (user_id,)).fetchone()["n"]
            self._db.execute("DELETE FROM help_messages WHERE user_id = ?", (user_id,))
        return n

    def facts(self, kind: str | None = None) -> list[dict]:
        rows = self._read("SELECT kind, subject, value FROM person_facts" + (" WHERE kind = ?" if kind else "") + " ORDER BY kind, subject", (kind,) if kind else ())
        return [{"kind": r["kind"], "subject": r["subject"], "value": json.loads(r["value"])} for r in rows]

    # ---------------------------------------------------------------- the day's spending (the cost cap per day)
    def spent_today(self, today: date | None = None) -> Decimal:
        rows = self._read("SELECT amount FROM spend WHERE day = ?", ((today or date.today()).isoformat(),))
        return Decimal(rows[0]["amount"]) if rows else Decimal(0)

    def set_spent_today(self, amount: Decimal, today: date | None = None) -> None:
        with self._lock:
            self._db.execute("INSERT OR REPLACE INTO spend (day, amount) VALUES (?, ?)", ((today or date.today()).isoformat(), str(amount)))

    def add_spent_today(self, amount: Decimal, today: date | None = None) -> None:
        """Add one run's cost to the day's total, in one step, so two runs at once never erase each other's spending."""
        day = (today or date.today()).isoformat()
        with self._lock:
            row = self._db.execute("SELECT amount FROM spend WHERE day = ?", (day,)).fetchone()
            total = (Decimal(row["amount"]) if row else Decimal(0)) + amount
            self._db.execute("INSERT OR REPLACE INTO spend (day, amount) VALUES (?, ?)", (day, str(total)))

    # ---------------------------------------------------------------- the day's requests to a free AI (its daily limit; gemini.DailyCounter)
    def ai_requests(self, day: str) -> int:
        rows = self._read("SELECT requests FROM ai_requests WHERE day = ?", (day,))
        return int(rows[0]["requests"]) if rows else 0

    def set_ai_requests(self, day: str, requests: int) -> None:
        with self._lock:
            self._db.execute("INSERT OR REPLACE INTO ai_requests (day, requests) VALUES (?, ?)", (day, int(requests)))


def open_store(data_dir: str | Path, url: str | None = None) -> "SqliteStore":
    """The store the app uses: Postgres when a database is configured (LOANPILOT_DATABASE_URL; the hosted backend, whose disk is wiped at every
    restart), else the SQLite file in the data folder (a laptop, the tests)."""
    import os

    url = url if url is not None else os.environ.get("LOANPILOT_DATABASE_URL")
    if url:
        from .postgres_store import PostgresStore

        return PostgresStore(url)
    return SqliteStore(Path(data_dir) / "loanpilot.db")
