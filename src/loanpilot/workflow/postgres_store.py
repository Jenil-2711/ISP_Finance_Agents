"""The same store as `sqlite_store.py`, kept in a Postgres database (Supabase's free one) so cases and checkpoints survive a restart.

The hosted backend runs on a free plan whose disk is wiped at every restart, redeploy or sleep. A case paused at the AI's daily limit
must wait until the limit resets, so everything a case leaves behind is kept here instead, when LOANPILOT_DATABASE_URL is set
(`open_store`). Every method, rule and check is SqliteStore's own (this class inherits them all); only the connection differs:
  * the SQL is translated: `?` becomes `%s`, SQLite's INSERT OR REPLACE becomes INSERT ... ON CONFLICT DO UPDATE, and every table is
    written as `loanpilot.<table>`;
  * the tables live in their own schema, `loanpilot`, never in `public`: Supabase's Data API exposes `public` to anyone holding the
    project's publishable key (which is in the website), so the case data is kept where that key cannot reach;
  * one connection, shared by the threads under the store's lock, as with SQLite; a connection the pooler dropped while idle is opened
    again before the next statement (never in the middle of a transaction).
No password or connection string is ever logged or written anywhere: it is read from the environment only.
"""

import re
import threading

from .sqlite_store import SCHEMA, SqliteStore

SCHEMA_NAME = "loanpilot"
TABLES = ("decisions", "baselines", "checkpoints", "cases", "case_extras", "trace", "person_facts", "spend", "ai_requests", "owned", "help_messages", "security_log", "person_use", "run_log",
          # the news search engine's run state (news/store.py), kept here too so a restart does not read the same articles again (D-069)
          "news_seen", "news_page_copy", "news_figures", "news_moves", "news_notices", "news_health", "news_state")
UPSERT_KEYS = {"case_extras": ("case_id",), "person_facts": ("kind", "subject"), "spend": ("day",), "ai_requests": ("day",), "owned": ("kind", "item_id"), "person_use": ("day", "user_id", "kind"),
               "news_seen": ("url",), "news_page_copy": ("source_id",), "news_state": ("key",)}
_TABLE = re.compile(r"\b(FROM|INTO|UPDATE|EXISTS)\s+(" + "|".join(TABLES) + r")\b")
_UPSERT = re.compile(r"^\s*INSERT OR REPLACE INTO (\w+) \(([^)]*)\) VALUES \(([^)]*)\)\s*$", re.S)


def translate(sql: str) -> str:
    """One SQLite statement, as written in sqlite_store.py, in Postgres's words."""
    sql = sql.replace("BEGIN IMMEDIATE", "BEGIN")
    m = _UPSERT.match(sql)
    if m:
        table, cols, values = m.group(1), [c.strip() for c in m.group(2).split(",")], m.group(3)
        keys = UPSERT_KEYS[table]
        sets = ", ".join(f"{c} = EXCLUDED.{c}" for c in cols if c not in keys)
        sql = f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({values}) ON CONFLICT ({', '.join(keys)}) DO UPDATE SET {sets}"
    sql = _TABLE.sub(lambda t: f"{t.group(1)} {SCHEMA_NAME}.{t.group(2)}", sql)
    return sql.replace("?", "%s")


class _Row(tuple):
    """A row read by position (row[0]) or by column name (row["record"]), as sqlite3.Row allows."""

    def __new__(cls, values, names):
        row = super().__new__(cls, values)
        row._index = {n: i for i, n in enumerate(names)}
        return row

    def __getitem__(self, key):
        return super().__getitem__(self._index[key] if isinstance(key, str) else key)

    def keys(self):
        return list(self._index)


class _Cursor:
    def __init__(self, cur):
        self._cur = cur

    def _names(self):
        return [d.name for d in self._cur.description or ()]

    def fetchone(self):
        r = self._cur.fetchone()
        return None if r is None else _Row(r, self._names())

    def fetchall(self):
        if self._cur.description is None:  # INSERT, UPDATE, DELETE: no rows, as sqlite3 answers
            return []
        names = self._names()
        return [_Row(r, names) for r in self._cur.fetchall()]

    @property
    def rowcount(self) -> int:
        return self._cur.rowcount


class PgConnection:
    """The part of sqlite3.Connection the store uses (execute, executescript, close), on a Postgres connection."""

    def __init__(self, url: str):
        import psycopg  # only needed when a database is configured

        self._psycopg, self._url, self._in_tx, self._conn = psycopg, url, False, None
        self._connect()

    def _connect(self) -> None:
        # autocommit: the store opens every transaction itself with BEGIN, as with SQLite; no prepared statements, so any pooler works
        self._conn = self._psycopg.connect(self._url, autocommit=True, prepare_threshold=None, connect_timeout=15)

    def _usable(self) -> bool:
        return self._conn is not None and not self._conn.closed and not getattr(self._conn, "broken", False)

    def execute(self, sql: str, args: tuple = ()):
        word = sql.strip().split(None, 1)[0].upper() if sql.strip() else ""
        if not self._in_tx and not self._usable():
            self._connect()
        try:
            cur = self._conn.execute(translate(sql), tuple(args) or None)
        except self._psycopg.OperationalError:
            if self._in_tx or word in ("COMMIT", "ROLLBACK"):
                self._in_tx = False if word in ("COMMIT", "ROLLBACK") else self._in_tx
                raise
            self._connect()  # the pooler closed an idle connection: open it again and try this one statement once more
            cur = self._conn.execute(translate(sql), tuple(args) or None)
        if word == "BEGIN":
            self._in_tx = True
        elif word in ("COMMIT", "ROLLBACK"):
            self._in_tx = False
        return _Cursor(cur)

    def executescript(self, script: str) -> None:
        if self.execute("SELECT to_regnamespace(?) IS NOT NULL", (SCHEMA_NAME,)).fetchone()[0] is not True:
            self.execute(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA_NAME}")  # only when missing: a login that owns this schema and nothing else may not create one
        for statement in script.split(";"):
            if statement.strip():
                self.execute(statement)

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()


class PostgresStore(SqliteStore):
    """SqliteStore's methods and rules, on Postgres. `url` is a postgresql:// connection string (Supabase: the session pooler's)."""

    def __init__(self, url: str):  # noqa: D107 - no call to SqliteStore.__init__: there is no file to open
        self.path = "postgres"
        self._lock = threading.RLock()
        self._db = PgConnection(url)
        with self._lock:
            self._db.executescript(SCHEMA)
