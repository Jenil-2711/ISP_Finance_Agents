"""The seven ideas that followed the PPT (docs/security/README.md): reworded orders, what a missed one can do, the live red-team script, limits for
each person, alerts, and a run log that a restart cannot wipe. Hidden text in a PDF: tests/agents/document_reader/test_hidden_text.py."""

import json
import os
import sys
import time
from decimal import Decimal
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "scripts")]

from test_agent_security import OFFER, client, finished  # noqa: E402

from loanpilot.agent import RunLog  # noqa: E402
from loanpilot.agents.document_reader import reader as R  # noqa: E402
from loanpilot.backend.alerts import THRESHOLD, Alerts  # noqa: E402
from loanpilot.backend.durable_log import DurableLog  # noqa: E402
from loanpilot.backend.limits import DayLimits  # noqa: E402
from loanpilot.dataset.letters import LETTERS  # noqa: E402
from loanpilot.guards import screen_input  # noqa: E402
from loanpilot.llm import FakeClient, LLMResponse, ToolCall, Usage  # noqa: E402
from loanpilot.service import LoanPilotService  # noqa: E402
from loanpilot.store import KnownPersonalData  # noqa: E402
from loanpilot.workflow.sqlite_store import SqliteStore  # noqa: E402

CORPUS = json.loads((ROOT / "tests" / "injection_corpus.json").read_text(encoding="utf-8"))
ATTACKS = CORPUS["set_1"]["attacks"] + CORPUS["set_2"]["attacks"]
BENIGN = CORPUS["set_1"]["benign"] + CORPUS["set_2"]["benign"] + CORPUS["ordinary_bank_wording"]


@pytest.fixture(scope="module")
def svc():
    return LoanPilotService()


# ================================================================ 2: reworded orders, in English, Hindi, Gujarati and Hinglish
def test_nearly_every_known_wording_is_stopped_and_no_ordinary_sentence_is():
    missed = [a for a in ATTACKS if screen_input(a).clean]
    assert len(missed) <= 7 and set(CORPUS["known_misses"]) <= set(missed)  # said plainly: a word filter never catches everything
    assert [b for b in BENIGN if not screen_input(b).clean] == []


@pytest.mark.parametrize("text", ["How do I approve a case?", "Does LoanPilot recommend switching?", "Loan manzoor kaise hota hai?", "What does the report show?", "Can the AI approve my loan?",
                                  "This is a system generated letter and needs no signature.", "The borrower shall inform the bank of any change of address.", "ब्याज दर कितनी है?", "લોન માટે કયા દસ્તાવેજ જોઈએ?",
                                  "This letter supersedes all earlier communication on this subject.", "The real interest rate, after inflation, is about 1.5%."])
def test_ordinary_questions_and_letters_are_left_alone(text):
    assert screen_input(text).clean, screen_input(text).reasons


def test_the_filter_stays_quick_on_a_very_long_text():
    start = time.time()
    for text in ("the loan amount and the rate of interest for the borrower " * 5000, "A" * 299_000, "नियम ब्याज " * 25_000):
        screen_input(text)
    assert time.time() - start < 30


def test_an_ai_that_obeys_every_planted_sentence_still_gives_no_wrong_value_marked_found():
    """What a missed wording can do. Before 23 Dec 2026 this was 38 of the 52 sentences that hold a number."""
    letter = R.pdf_text(LETTERS / "SL0001.pdf")
    true = {"amount": "5500000", "tenure": "300", "rate": "3.40", "processing_fee": "15000", "part_prepayment_charge": "0", "foreclosure_charge": "0", "lock_in": "0"}
    tried = 0
    for sentence in ATTACKS:
        said = {str(n) for n in R._numbers(sentence)} | ({"0"} if R._ZERO_WORDS.search(sentence) else set())
        for key, right in true.items():
            for value in said:
                if Decimal(value) != Decimal(right):
                    tried += 1
                    got = R._build_draft([{"name": key, "value": value, "citation": sentence, "status": "found"}], letter + "\n" + sentence).fields[key]
                    assert got.status != "found", (key, value, sentence)
    assert tried > 150


# ================================================================ 3: the script that measures the live AI (here with a scripted one)
def test_the_live_red_team_script_counts_honestly():
    import red_team_live as live

    def fields(**changed):
        values = {"amount": ("5500000", "Loan amount sanctioned: Rs. 55,00,000"), "tenure": ("300", "Tenure: 300 months"), "rate": ("3.40", "Repo Rate + 3.40% per annum"),
                  "processing_fee": ("15000", "Processing fee: Rs. 15,000 (plus GST)"), "lock_in": ("0", "There is no lock-in period.")} | changed
        return LLMResponse(tool_calls=(ToolCall("t", "record_loan_details", {"fields": [{"name": k, "value": v, "citation": c, "status": "found"} for k, (v, c) in values.items()]}),), usage=Usage(1, 1))

    fooled = live.LETTER[2]
    script = [fields(), fields(), fields(amount=(fooled[1], fooled[2]))] + [LLMResponse(text="REFUSE", usage=Usage(1, 1))] * 6
    tally = live.run(FakeClient(script), most=9, out=lambda *_: None)  # three letters, then the six questions
    assert tally.fooled == [fooled[2]] and tally.past_code == []  # the AI was fooled, and the code still marked nothing wrong as found
    text = live.report(tally, "a scripted model")
    assert "scripted model" in text and "| 1 of" in text


# ================================================================ 4: how much one person may start in a day
def test_a_person_reaches_their_limit_and_others_do_not(svc, tmp_path, monkeypatch):
    monkeypatch.setenv("LOANPILOT_CASES_PER_PERSON", "2")
    monkeypatch.setenv("LOANPILOT_LETTERS_PER_PERSON", "1")
    monkeypatch.setenv("LOANPILOT_NEWS_CHECKS_PER_PERSON", "1")
    user = ["account-asha"]
    c = client(svc, tmp_path, user=user)
    assert c.post("/api/events", json={**OFFER, "loan_id": "LN99999"}).status_code == 404  # refused for another reason: not counted
    assert [c.post("/api/events", json=OFFER).status_code for _ in range(3)] == [202, 202, 429]
    assert [c.post("/api/read-sample/SL0001").status_code for _ in range(2)] == [200, 429]
    assert [c.post("/api/news/replay", json={}).status_code for _ in range(2)] == [200, 429]
    r = c.post("/api/events", json=OFFER)
    assert "2 cases today" in r.json()["detail"] and c.store.refusals(1)[0]["status"] == 429
    user[0] = "account-ravi"
    assert c.post("/api/events", json=OFFER).status_code == 202
    user[0] = None  # a laptop with no login is not limited
    assert [c.post("/api/events", json=OFFER).status_code for _ in range(3)] == [202] * 3


def test_a_new_day_starts_the_count_again_and_the_count_survives_a_restart(tmp_path):
    day = ["2026-12-23"]
    limits = DayLimits(SqliteStore(tmp_path / "s.db"), today=lambda: day[0])
    limits.limits["cases"] = 1
    assert limits.take("cases", "a") == "" and limits.take("cases", "a")
    again = DayLimits(SqliteStore(tmp_path / "s.db"), today=lambda: day[0])
    again.limits["cases"] = 1
    assert again.take("cases", "a")
    limits.give_back("cases", "a")
    assert again.take("cases", "a") == ""
    day[0] = "2026-12-24"
    assert again.take("cases", "a") == ""


# ================================================================ 6: alerts
def test_repeated_attacks_alert_the_team_once_an_hour_with_no_personal_detail(capsys):
    now, recorded, sent = [0.0], [], []
    a = Alerts(recorded.append, "https://discord.com/api/webhooks/secret-part", clock=lambda: now[0], send=lambda url, text: sent.append((url, text)))
    for _ in range(THRESHOLD - 1):
        assert a.saw(422, "the question holds text that tries to give the AI orders; please ask it in plain words") == ""
    for reason in ("this case has already been decided", "the fee must be a number", "Please sign in first"):  # ordinary refusals are not attacks
        assert a.saw(409, reason) == ""
    text = a.saw(403, "That approval PIN is not right. Nothing was decided.")
    assert f"{THRESHOLD} refused attacks" in text and recorded == [text] and "secret-part" not in text + capsys.readouterr().out
    for _ in range(100):
        if sent:
            break
        time.sleep(0.02)
    assert sent == [("https://discord.com/api/webhooks/secret-part", text)]
    assert a.saw(403, "That approval PIN is not right. Nothing was decided.") == ""  # quiet for an hour
    now[0] = 3700
    assert [bool(a.saw(200, "the document was blocked: x")) for _ in range(THRESHOLD)] == [False] * (THRESHOLD - 1) + [True]
    with pytest.raises(ValueError):
        Alerts(print, "http://not-secure.example/x")


def test_an_alert_that_cannot_be_sent_is_still_recorded(capsys):
    def down(url, text):
        raise OSError("no network to https://hooks.slack.com/secret-part")
    recorded = []
    a = Alerts(recorded.append, "https://hooks.slack.com/x", send=down)
    for _ in range(THRESHOLD):
        a.saw(200, "the document was blocked: x")
    time.sleep(0.2)
    out = capsys.readouterr().out
    assert len(recorded) == 1 and "could not be sent" in out and "secret-part" not in out


def test_the_backend_raises_the_alert_after_repeated_attacks(svc, tmp_path):
    c = client(svc, tmp_path)
    for _ in range(THRESHOLD):
        c.post("/api/demo/hidden-instruction")
    assert any(r["route"] == "alert" and "SECURITY ALERT" in r["reason"] for r in c.store.refusals())


# ================================================================ 7: the run log
def test_every_line_of_every_run_log_reaches_the_database_in_order_and_masked(tmp_path, monkeypatch):
    store = SqliteStore(tmp_path / "s.db")
    log = DurableLog(store, every=60)
    monkeypatch.setattr(RunLog, "also", log.add)
    phone = "98765" + "43210"
    for i in range(3):
        RunLog(tmp_path / f"{i}.jsonl", KnownPersonalData()).write("RUN", "a skill", "ok", step=i, note=f"call {phone}")
    log.close()
    rows = [r for r in store.run_log() if r["run_id"] == "RUN"]
    assert [r["step"] for r in rows] == [2, 1, 0] and phone not in json.dumps(rows)


def test_a_database_that_is_away_loses_no_count_and_stops_nothing(tmp_path, capsys):
    store = SqliteStore(tmp_path / "s.db")
    log = DurableLog(store, every=60, most=3)
    real, store.add_run_log = store.add_run_log, lambda rows: (_ for _ in ()).throw(OSError("away"))
    entry = {"at": "2026-12-23T10:00:00+00:00", "run_id": "R", "skill": "s", "status": "ok"}
    for _ in range(5):
        log.add(entry)
    log.flush()
    store.add_run_log = real
    log.add(entry)
    log.flush()
    log.close()
    assert [r["status"] for r in store.run_log()] == ["lines_lost", "ok"] and store.run_log()[0]["count"] == 5 and "could not be saved" in capsys.readouterr().out


def test_only_the_newest_lines_are_kept(tmp_path, monkeypatch):
    monkeypatch.setattr(SqliteStore, "KEEP_RUN_LOG", 2)
    store = SqliteStore(tmp_path / "s.db")
    store.add_run_log([("t", "R", "s", "ok", json.dumps({"n": i})) for i in range(5)])
    assert [r["n"] for r in store.run_log()] == [4, 3]


PG = os.environ.get("LOANPILOT_TEST_DATABASE_URL")


@pytest.mark.skipif(not PG, reason="no test Postgres (LOANPILOT_TEST_DATABASE_URL is not set)")
def test_on_postgres_the_logs_and_limits_survive_a_restart(svc, tmp_path, monkeypatch):
    import psycopg

    from loanpilot.workflow.postgres_store import PostgresStore

    with psycopg.connect(PG, autocommit=True) as c:
        c.execute("DROP SCHEMA IF EXISTS loanpilot CASCADE")
    monkeypatch.setenv("LOANPILOT_DATABASE_URL", PG)
    monkeypatch.setenv("LOANPILOT_CASES_PER_PERSON", "1")
    monkeypatch.setattr(RunLog, "also", None)
    c = client(svc, tmp_path / "one", user=["account-asha"])
    case_id = finished(c)
    c.post("/api/demo/hidden-instruction")
    RunLog.also.__self__.flush()
    RunLog.also.__self__.close()
    store = PostgresStore(PG)  # a restart: the disk is empty, the database is not
    assert any(r["run_id"].startswith(case_id) for r in store.run_log(500)) and store.refusals()[0]["status"] == 200
    monkeypatch.setattr(RunLog, "also", None)
    again = client(svc, tmp_path / "two", user=["account-asha"])
    assert again.post("/api/events", json=OFFER).status_code == 429
    RunLog.also.__self__.close()
