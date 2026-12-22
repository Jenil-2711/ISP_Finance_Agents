"""The Postgres store keeps every promise of the SQLite store: the same tests, run against a real Postgres database.

They run only where a test database is given, and are skipped otherwise (a laptop or CI with no Postgres):
    LOANPILOT_TEST_DATABASE_URL=postgresql://postgres@127.0.0.1:55432/postgres python3 -m pytest -q tests/workflow/test_postgres_store.py
Each test starts from an empty `loanpilot` schema, so never point this at the real (Supabase) database.
"""

import os
import threading

import pytest

import test_sqlite_store as same  # the SQLite store's own tests, run here again with the Postgres fixture below
from loanpilot.workflow.postgres_store import PostgresStore, translate
from loanpilot.workflow.sqlite_store import SqliteStore, open_store

URL = os.environ.get("LOANPILOT_TEST_DATABASE_URL")
needs_db = pytest.mark.skipif(not URL, reason="no test Postgres (LOANPILOT_TEST_DATABASE_URL is not set)")
KNOWN, decision, waiting_case = same.KNOWN, same.decision, getattr(same, "waiting_case", None)


def fresh() -> PostgresStore:
    import psycopg

    with psycopg.connect(URL, autocommit=True) as c:
        c.execute("DROP SCHEMA IF EXISTS loanpilot CASCADE")
    return PostgresStore(URL)


@pytest.fixture
def store():
    s = fresh()
    yield s
    s.close()


# ---------------------------------------------------------------- the SQLite store's tests, unchanged, on Postgres
for _name in ("test_records_get_numbered_ids_and_are_read_back_exactly", "test_a_decision_that_differs_from_the_recommendation_needs_a_reason",
              "test_personal_data_is_refused_and_nothing_is_saved", "test_checkpoints_are_numbered_per_run_and_one_run_does_not_pick_up_another",
              "test_a_new_baseline_replaces_the_old_one_and_the_old_one_is_kept", "test_a_case_round_trips_and_ids_count_up",
              "test_a_forged_case_is_refused_when_loaded_and_when_saved", "test_the_trace_is_numbered_masked_and_can_be_read_from_any_point",
              "test_the_persons_own_values_and_the_days_spending_are_kept", "test_extras_are_masked",
              "test_a_new_case_gets_its_id_from_the_store_and_a_taken_id_is_never_overwritten",
              "test_the_owner_of_a_case_or_letter_is_kept_and_only_they_see_it",
              "test_the_help_chat_is_the_persons_own_masked_and_gone_after_three_months"):
    globals()[_name] = needs_db(getattr(same, _name))


# ---------------------------------------------------------------- what only Postgres needs
@needs_db
def test_a_record_cannot_be_overwritten_by_the_same_id(store):
    import psycopg

    store.record_decision(decision(), known=KNOWN)
    with pytest.raises(psycopg.errors.UniqueViolation):  # the table has no update path: the database itself refuses a second row with the same id
        store._db.execute("INSERT INTO decisions (id, n, saved_at, record) VALUES ('DEC-0001', 9, 'x', '{}')")


@needs_db
def test_everything_survives_a_new_connection():
    first = fresh()
    first.record_decision(decision(), known=KNOWN)
    first.save_checkpoint("RUN1", {"done": ["monitor"]}, known=KNOWN)
    first.set_ai_requests("2026-12-21", 37)
    first.close()
    again = PostgresStore(URL)  # what a restarted server does
    assert again.decision("DEC-0001")["chosen"] == "a"
    assert again.last_checkpoint("RUN1")["state"] == {"done": ["monitor"]}
    assert again.ai_requests("2026-12-21") == 37 and again.ai_requests("2026-12-22") == 0
    again.close()


@needs_db
def test_the_tables_are_kept_out_of_the_public_schema(store):
    rows = store._db.execute("SELECT table_schema, table_name FROM information_schema.tables WHERE table_name = 'cases'").fetchall()
    assert [(r[0], r[1]) for r in rows] == [("loanpilot", "cases")]  # Supabase's Data API exposes "public" to the website's key; never put case data there


@needs_db
def test_a_dropped_connection_is_opened_again(store):
    store.record_decision(decision(), known=KNOWN)
    store._db._conn.close()  # what a pooler does to an idle connection
    assert store.decision("DEC-0001")["chosen"] == "a"
    assert store.record_decision(decision(), known=KNOWN) == "DEC-0002"


@needs_db
def test_many_threads_at_once_never_fail_or_lose_a_row(store):
    errors = []

    def work():
        try:
            for _ in range(10):
                store.record_decision(decision(), known=KNOWN)
                store.case_ids()
        except Exception as exc:  # noqa: BLE001 - the test counts every failure
            errors.append(exc)

    threads = [threading.Thread(target=work) for _ in range(5)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert not errors
    assert store._db.execute("SELECT COUNT(*) FROM decisions").fetchone()[0] == 50


@needs_db
def test_the_gemini_day_count_lives_in_the_database(store, tmp_path):
    from loanpilot.gemini import DailyCounter, DailyLimitReached

    c = DailyCounter(tmp_path / "unused.json", 2, today=lambda: "2026-12-21", store=store)
    assert c.take() == 1 and c.take() == 2
    with pytest.raises(DailyLimitReached):
        c.take()
    assert not (tmp_path / "unused.json").exists()
    assert DailyCounter(tmp_path / "x.json", 2, today=lambda: "2026-12-21", store=PostgresStore(URL)).status()["requests_today"] == 2  # after a restart


# ---------------------------------------------------------------- no database needed
def test_the_sql_is_translated_for_postgres():
    assert translate("SELECT record FROM cases WHERE case_id = ?") == "SELECT record FROM loanpilot.cases WHERE case_id = %s"
    assert translate("BEGIN IMMEDIATE") == "BEGIN"
    assert translate("INSERT OR REPLACE INTO spend (day, amount) VALUES (?, ?)") == \
        "INSERT INTO loanpilot.spend (day, amount) VALUES (%s, %s) ON CONFLICT (day) DO UPDATE SET amount = EXCLUDED.amount"
    assert translate("CREATE TABLE IF NOT EXISTS trace (case_id TEXT)") == "CREATE TABLE IF NOT EXISTS loanpilot.trace (case_id TEXT)"
    assert translate("UPDATE cases SET state = ? WHERE case_id = ?") == "UPDATE loanpilot.cases SET state = %s WHERE case_id = %s"


def test_open_store_picks_postgres_only_when_a_database_is_given(tmp_path, monkeypatch):
    monkeypatch.delenv("LOANPILOT_DATABASE_URL", raising=False)
    s = open_store(tmp_path)
    assert type(s) is SqliteStore and (tmp_path / "loanpilot.db").exists()
    s.close()
