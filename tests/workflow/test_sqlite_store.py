"""The SQLite store: the same promises as the JSON store (never edited, no personal data), plus cases, trace, facts and spend."""

import json
import sqlite3
from decimal import Decimal

import pytest

from loanpilot.store import Decision, KnownPersonalData, PersonalDataError
from loanpilot.workflow.cases import Case, CaseError, Proposal
from loanpilot.workflow.sqlite_store import SqliteStore

KNOWN = KnownPersonalData(names=("Ananya Rao",), addresses=("12 Lake Road",))


def decision(**over):
    base = dict(borrower_id="B0001", loan_id="LN00001", event="rate_change", options_shown=("a", "b"), recommended="a", chosen="a", reason="",
                engine_version="0.1.0", dataset_version="1.0", numbers_shown={"emi": Decimal("31361.24")})
    return Decision(**{**base, **over})


@pytest.fixture
def store(tmp_path):
    return SqliteStore(tmp_path / "lp.db")


def test_records_get_numbered_ids_and_are_read_back_exactly(store):
    assert store.record_decision(decision(), known=KNOWN) == "DEC-0001"
    assert store.record_decision(decision(), known=KNOWN) == "DEC-0002"
    d = store.decision("DEC-0001")
    assert d["chosen"] == "a" and d["numbers_shown"] == {"emi": "31361.24"} and d["decision_id"] == "DEC-0001"


def test_everything_survives_closing_and_reopening_the_file(tmp_path):
    first = SqliteStore(tmp_path / "x.db")
    first.record_decision(decision(), known=KNOWN)
    first.save_checkpoint("RUN1", {"done": ["monitor"]}, known=KNOWN)
    first.close()
    again = SqliteStore(tmp_path / "x.db")
    assert again.decision("DEC-0001")["borrower_id"] == "B0001"
    assert again.last_checkpoint("RUN1")["state"] == {"done": ["monitor"]}
    assert again.record_decision(decision(), known=KNOWN) == "DEC-0002"  # numbering carries on


def test_a_decision_that_differs_from_the_recommendation_needs_a_reason(store):
    with pytest.raises(ValueError):
        store.record_decision(decision(chosen="b"), known=KNOWN)
    assert store.record_decision(decision(chosen="b", reason="I prefer a shorter loan"), known=KNOWN)


def test_personal_data_is_refused_and_nothing_is_saved(store):
    with pytest.raises(PersonalDataError):
        store.record_decision(decision(chosen="b", reason="Ananya Rao asked me to"), known=KNOWN)
    with pytest.raises(PersonalDataError):
        store.save_checkpoint("RUN1", {"note": "lives at 12 Lake Road"}, known=KNOWN)
    with pytest.raises(PersonalDataError):
        store.record_decision(decision(chosen="b", reason="call me on 9876543210"), known=KNOWN)
    assert store._db.execute("SELECT COUNT(*) FROM decisions").fetchone()[0] == 0
    assert store.last_checkpoint("RUN1") is None


def test_a_record_cannot_be_overwritten_by_the_same_id(store):
    store.record_decision(decision(), known=KNOWN)
    with pytest.raises(sqlite3.IntegrityError):  # the table has no update path: a second row with the same id is refused by the database itself
        store._db.execute("INSERT INTO decisions (id, n, saved_at, record) VALUES ('DEC-0001', 9, 'x', '{}')")


def test_checkpoints_are_numbered_per_run_and_one_run_does_not_pick_up_another(store):
    assert store.save_checkpoint("RUN1", {"n": 1}, known=KNOWN) == "RUN1-001"
    assert store.save_checkpoint("RUN1-A", {"n": 9}, known=KNOWN) == "RUN1-A-001"
    assert store.save_checkpoint("RUN1", {"n": 2}, known=KNOWN) == "RUN1-002"
    assert store.last_checkpoint("RUN1")["state"] == {"n": 2}
    assert store.last_checkpoint("RUN1-A")["state"] == {"n": 9}
    assert store.last_checkpoint("NOPE") is None


def test_a_new_baseline_replaces_the_old_one_and_the_old_one_is_kept(store):
    d = store.record_decision(decision(), known=KNOWN)
    first = store.save_baseline("LN00001", {"emi": "1"}, d, known=KNOWN)
    second = store.save_baseline("LN00001", {"emi": "2"}, d, known=KNOWN)
    assert store.current_baseline("LN00001")["baseline_id"] == second
    assert store.current_baseline("LN00001")["replaces"] == first
    assert [b["baseline_id"] for b in store.baselines_of("LN00001")] == [first, second]
    assert store.current_baseline("LN00002") is None
    with pytest.raises(FileNotFoundError):
        store.save_baseline("LN00001", {}, "DEC-9999", known=KNOWN)  # a baseline must come from a recorded decision


def waiting_case(case_id="CASE-0001"):
    c = Case(case_id, "B0001", "rate_change", "LN00001", {"effective_date": "2026-12-04"})
    c.start()
    c.propose(Proposal(("a", "b"), "a", "text", True))
    return c


def test_a_case_round_trips_and_ids_count_up(store):
    assert store.next_case_id() == "CASE-0001"
    store.save_case(waiting_case())
    assert store.next_case_id() == "CASE-0002"
    c = store.load_case("CASE-0001")
    assert c.state == "waiting_for_approval" and c.proposal.recommended == "a" and c.detail == {"effective_date": "2026-12-04"}
    c.decide("approve", "person")
    store.save_case(c)
    assert store.load_case("CASE-0001").decision["chosen"] == "a"
    assert store.case_ids() == ["CASE-0001"] and store.case_ids(state="approved") == ["CASE-0001"] and store.case_ids(state="new") == []
    assert store.case_ids(borrower_id="B0002") == []


def test_a_forged_case_is_refused_when_loaded_and_when_saved(store):
    store.save_case(waiting_case())
    forged = json.loads(store._db.execute("SELECT record FROM cases").fetchone()[0])
    forged["state"] = "approved"  # approved with no decision, by nobody
    store._db.execute("UPDATE cases SET record = ?", (json.dumps(forged),))
    with pytest.raises(CaseError):
        store.load_case("CASE-0001")
    broken = waiting_case("CASE-0002")
    broken.state = "approved"
    with pytest.raises(CaseError):
        store.save_case(broken)
    with pytest.raises(CaseError):
        store.load_case("CASE-0404")


def test_the_trace_is_numbered_masked_and_can_be_read_from_any_point(store):
    assert store.add_trace("CASE-0001", {"kind": "tool_call", "note": "Ananya Rao"}, KNOWN) == 1
    assert store.add_trace("CASE-0001", {"kind": "answer"}, KNOWN) == 2
    assert store.add_trace("CASE-0002", {"kind": "answer"}, KNOWN) == 1
    rows = store.trace("CASE-0001")
    assert [r["seq"] for r in rows] == [1, 2] and "Ananya Rao" not in json.dumps(rows)
    assert [r["seq"] for r in store.trace("CASE-0001", after=1)] == [2]


def test_the_persons_own_values_and_the_days_spending_are_kept(store):
    store.save_fact("conversion_fee", "LN00001", {"fee": "5000"})
    store.save_fact("conversion_fee", "LN00001", {"fee": "6000"})  # a person may correct a value they gave
    store.save_fact("investment_return", "B0001", {"pct": "8", "basis": "before tax"})
    assert store.facts("conversion_fee") == [{"kind": "conversion_fee", "subject": "LN00001", "value": {"fee": "6000"}}]
    assert len(store.facts()) == 2
    assert store.spent_today() == Decimal(0)
    store.set_spent_today(Decimal("0.25"))
    assert store.spent_today() == Decimal("0.25")


def test_extras_are_masked(store):
    store.save_extra("CASE-0001", {"note": "Ananya Rao"}, KNOWN)
    assert "Ananya Rao" not in json.dumps(store.extra("CASE-0001")) and store.extra("CASE-0009") == {}


def test_many_threads_reading_and_writing_at_once_never_fail_or_lose_a_row(tmp_path):
    """The backend runs cases on several threads over one connection: concurrent reads, writes and new cases must all succeed and stay in order."""
    import threading

    store = SqliteStore(tmp_path / "busy.db")
    errors, ids = [], []

    def writer(n: int):
        try:
            for i in range(25):
                store.add_trace(f"CASE-{n:04d}", {"kind": "tick", "i": i})
                store.record_decision(decision(), known=KNOWN)
                store.save_checkpoint(f"RUN{n}", {"i": i}, known=KNOWN)
                store.save_fact("conversion_fee", f"LN{n:05d}", {"fee": str(i)})
        except Exception as exc:  # noqa: BLE001
            errors.append(repr(exc))

    def opener():
        try:
            for _ in range(25):
                case = Case("(new)", "B0001", "rate_change", "LN00001", {})
                ids.append(store.add_case(case))
        except Exception as exc:  # noqa: BLE001
            errors.append(repr(exc))

    def reader():
        try:
            for _ in range(60):
                store.case_ids(), store.facts(), store.spent_today(), store.trace("CASE-0001"), store.last_checkpoint("RUN1")
                for c in store.case_ids()[:3]:
                    store.load_case(c)
        except Exception as exc:  # noqa: BLE001
            errors.append(repr(exc))

    threads = [threading.Thread(target=writer, args=(n,)) for n in range(1, 5)] + [threading.Thread(target=opener) for _ in range(2)] + [threading.Thread(target=reader) for _ in range(3)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert errors == []
    assert [r["seq"] for r in store.trace("CASE-0001")] == list(range(1, 26))  # every tick, numbered with no gap or repeat
    assert store._db.execute("SELECT COUNT(*) FROM decisions").fetchone()[0] == 100
    assert sorted(store.case_ids()) == sorted(ids) and len(set(ids)) == len(ids)  # no two cases took the same id, and none overwrote another


def test_a_new_case_gets_its_id_from_the_store_and_a_taken_id_is_never_overwritten(store):
    a = Case("(new)", "B0001", "rate_change", "LN00001", {})
    b = Case("(new)", "B0002", "bonus", "LN00002", {})
    assert store.add_case(a) == "CASE-0001" and a.case_id == "CASE-0001" and store.add_case(b) == "CASE-0002"
    assert store.load_case("CASE-0001").borrower_id == "B0001" and store.load_case("CASE-0002").borrower_id == "B0002"
    broken = Case("(new)", "B0003", "rate_change", "LN00003", {})
    broken.state = "approved"  # a case that breaks its own rules is refused, and the failed attempt takes no id
    with pytest.raises(CaseError):
        store.add_case(broken)
    assert store.next_case_id() == "CASE-0003" and store.case_ids() == ["CASE-0001", "CASE-0002"]


def test_the_owner_of_a_case_or_letter_is_kept_and_only_they_see_it(store):  # D-070: the signed-in person's own sphere
    store.set_owner("case", "CASE-0001", "user-a")
    store.set_owner("letter", "abc", "user-a", {"terms": {"lender": "Bank of Test", "amount": "500000"}})
    store.set_owner("case", "CASE-0002", "user-b")
    mine = store.owned_by("user-a")
    assert [(x["kind"], x["item_id"]) for x in mine] == [("case", "CASE-0001"), ("letter", "abc")]
    assert mine[1]["record"]["terms"]["lender"] == "Bank of Test"
    assert [x["item_id"] for x in store.owned_by("user-b")] == ["CASE-0002"] and store.owned_by("nobody") == []
    store.set_owner("case", "CASE-0001", "user-a")  # recorded again: replaced, never doubled
    assert len(store.owned_by("user-a")) == 2
    with pytest.raises(ValueError):
        store.set_owner("borrower", "x", "user-a")
    with pytest.raises(ValueError):
        store.set_owner("case", "x", "")


def test_the_help_chat_is_the_persons_own_masked_and_gone_after_three_months(store):  # D-073
    store.add_help_message("user-a", "you", "My PAN is ABCDE1234F. Why is my case paused?", at="2026-01-01T10:00:00.000000+00:00")
    store.add_help_message("user-a", "help", "It continues by itself.", at="2026-06-01T10:00:00.000000+00:00")
    store.add_help_message("user-b", "you", "What is EMI?", at="2026-06-01T11:00:00.000000+00:00")
    mine = store.help_messages("user-a")
    assert [m["role"] for m in mine] == ["you", "help"] and "ABCDE1234F" not in mine[0]["text"]  # personal details are never kept
    assert [m["text"] for m in store.help_messages("user-b")] == ["What is EMI?"]  # another person's chat is never shown
    assert store.help_questions_since("user-a", "2026-05-01T00:00:00+00:00") == 0 and store.help_questions_since("user-b", "2026-05-01T00:00:00+00:00") == 1
    assert store.purge_help_messages("2026-03-01T00:00:00+00:00") == 1  # older than 3 months: gone
    assert [m["role"] for m in store.help_messages("user-a")] == ["help"]
    assert store.clear_help_messages("user-a") == 1 and store.help_messages("user-a") == [] and len(store.help_messages("user-b")) == 1
    with pytest.raises(ValueError):
        store.add_help_message("user-a", "system", "x")
