"""D-066: when the live AI's requests for today run out, a case pauses with its work saved and continues from there when the limit resets.

The agents run on the demo model behind a stand-in "free tier" that answers a set number of requests and then raises the daily-limit
error, as Gemini's client does. The promises checked:
  * the case pauses (never handed to the demo model, never failed), and its checkpoint holds every AI answer of the run;
  * when the limit resets it continues and reaches the same proposal as a case that was never paused, with no request asked twice,
    wherever it was paused (every possible point is tried);
  * a pause survives a restart, a new case on a used-up day pauses at once, and a saved answer is never used for a different request.
"""

import json
import os

import pytest

from loanpilot.agent import RunLog
from loanpilot.backend.demo_model import DemoModel
from loanpilot.gemini import DailyLimitReached
from loanpilot.service import LoanPilotService
from loanpilot.store import KnownPersonalData
from loanpilot.workflow.cases import ANALYSING, PAUSED, WAITING, Case, CaseError
from loanpilot.workflow.orchestrator import Event, Orchestrator
from loanpilot.workflow.sqlite_store import SqliteStore


@pytest.fixture(scope="module")
def svc():
    return LoanPilotService()


class FreeTier:
    """Today's requests: `left` answers, then the daily-limit error. `reset()` is midnight. Counts every request that reached the AI."""

    def __init__(self, svc, left: int):
        self.svc, self.left, self.asked = svc, left, 0

    def reset(self, left: int = 10_000) -> None:
        self.left = left

    def client(self):
        tier, demo = self, DemoModel(self.svc)

        class Client:
            calls = 0  # the fallback client's count would live here; the recorder reads it

            def complete(self, **kw):
                if tier.left <= 0:
                    raise DailyLimitReached("today's free Gemini requests are used up (500 of 500)")
                tier.left -= 1
                tier.asked += 1
                return demo.complete(**kw)

        return Client()


def rig(svc, tmp_path, left, store=None):
    tier = FreeTier(svc, left)
    store = store or SqliteStore(tmp_path / "lp.db")
    orch = Orchestrator(svc, store, tier.client, RunLog(tmp_path / "log.jsonl", KnownPersonalData()), model="scripted")
    return tier, store, orch


EVENTS = {
    "rate_change": lambda svc: Event("rate_change", svc.borrower_of("LN00005"), "LN00005", {"effective_date": "2026-12-04"}),
    "new_offer": lambda svc: Event("new_offer", svc.borrower_of("LN00001"), "LN00001", {}),
    "loan_order": lambda svc: Event("borrower_question", "B0007", None, {"topic": "loan_order", "amount": "100000"}),
}


def uninterrupted(svc, tmp_path, kind):
    tier, store, orch = rig(svc, tmp_path / f"u-{kind}", 10_000)
    case = orch.submit(EVENTS[kind](svc))
    assert case.state == WAITING
    return case, tier.asked


@pytest.mark.parametrize("kind", sorted(EVENTS))
def test_paused_anywhere_it_continues_to_the_same_proposal_without_asking_twice(svc, tmp_path, kind):
    whole, total = uninterrupted(svc, tmp_path, kind)
    assert total >= 3
    for k in range(total):  # pause after 0, 1, ... total-1 answers
        tier, store, orch = rig(svc, tmp_path / f"{kind}-{k}", k)
        case = orch.submit(EVENTS[kind](svc))
        assert case.state == PAUSED, (k, case.state, case.history[-1].note)
        saved = store.checkpoint(case.checkpoint_id)["state"]
        assert len(saved["replay"]) == k and saved["paused_for"] == "the AI's daily limit"
        extra = store.extra(case.case_id)["paused"]
        assert extra["answers_saved"] == k and extra["checkpoint_id"] == case.checkpoint_id
        tier.reset()
        done = orch.continue_paused(case.case_id)
        assert done.state == WAITING, (k, done.history[-1].note)
        assert done.proposal.recommended == whole.proposal.recommended and done.proposal.options == whole.proposal.options
        assert done.proposal.numbers_verified
        assert tier.asked == total, f"paused after {k}: the AI was asked {tier.asked} times in all, {total} without a pause"
        assert "paused" not in store.extra(done.case_id)  # the finished case's record no longer says it is paused


def test_a_case_can_pause_again_and_still_finish(svc, tmp_path):
    _, total = uninterrupted(svc, tmp_path, "rate_change")
    tier, store, orch = rig(svc, tmp_path / "twice", 2)
    case = orch.submit(EVENTS["rate_change"](svc))
    assert case.state == PAUSED
    tier.reset(2)  # the next day is short too
    case = orch.continue_paused(case.case_id)
    assert case.state == PAUSED and len(store.checkpoint(case.checkpoint_id)["state"]["replay"]) == 4
    tier.reset()
    assert orch.continue_paused(case.case_id).state == WAITING and tier.asked == total
    states = [t.to_state for t in store.load_case(case.case_id).history]
    assert states == ["analysing", "paused", "analysing", "paused", "analysing", "waiting_for_approval"]


def test_a_new_case_on_a_used_up_day_pauses_at_once_and_nothing_falls_back(svc, tmp_path):
    tier, store, orch = rig(svc, tmp_path, 0)
    case = orch.submit(EVENTS["new_offer"](svc))
    assert case.state == PAUSED and store.checkpoint(case.checkpoint_id)["state"]["replay"] == []
    assert "continues by itself when the limit resets" in case.history[-1].note


def test_a_pause_survives_a_restart(svc, tmp_path):
    _, total = uninterrupted(svc, tmp_path, "rate_change")
    tier, store, orch = rig(svc, tmp_path / "r", 3)
    case = orch.submit(EVENTS["rate_change"](svc))
    store.close()
    tier2, store2, orch2 = rig(svc, tmp_path / "r", 10_000)  # a new process over the same database
    assert orch2.recover() == []  # a paused case is not handed over by a restart: it waits for the limit
    assert store2.load_case(case.case_id).state == PAUSED
    assert orch2.continue_paused(case.case_id).state == WAITING
    assert tier.asked + tier2.asked == total


def test_a_saved_answer_is_never_used_for_a_different_request(svc, tmp_path):
    _, total = uninterrupted(svc, tmp_path, "rate_change")
    tier, store, orch = rig(svc, tmp_path / "d", 4)
    case = orch.submit(EVENTS["rate_change"](svc))
    cp = store.checkpoint(case.checkpoint_id)
    replay = cp["state"]["replay"]
    replay[1]["key"] = "a-different-request"  # as if the second request were not the same any more
    forged = store.save_checkpoint(cp["run_id"], cp["state"], known=KnownPersonalData())
    record = store.load_case(case.case_id).to_dict()
    record["checkpoint_id"] = forged
    store.save_case(Case.from_dict(record))
    tier.reset()
    done = orch.continue_paused(case.case_id)
    assert done.state == WAITING
    assert tier.asked == total + 3  # the first answer was replayed; from the second on, the live AI answered again


def test_only_a_paused_case_can_be_continued(svc, tmp_path):
    tier, store, orch = rig(svc, tmp_path, 10_000)
    case = orch.submit(EVENTS["new_offer"](svc))
    with pytest.raises(CaseError, match="only a paused case can be continued"):
        orch.continue_paused(case.case_id)


def test_the_case_rules_for_a_pause():
    c = Case("CASE-0001", "B0001", "new_offer", "LN00001")
    c.start()
    with pytest.raises(CaseError):
        c.pause("used up", "")  # a pause names its checkpoint
    c.pause("used up", "CASE-0001-a1-001")
    assert c.state == PAUSED and c.checkpoint_id == "CASE-0001-a1-001"
    with pytest.raises(CaseError):
        c.resume("person")  # resume is for a handed-over case; a paused one continues by itself
    c.continue_paused()
    assert c.state == ANALYSING
    assert Case.from_dict(json.loads(json.dumps(c.to_dict()))).state == ANALYSING  # the history with a pause loads back


@pytest.mark.skipif(not os.environ.get("LOANPILOT_TEST_DATABASE_URL"), reason="no test Postgres (LOANPILOT_TEST_DATABASE_URL is not set)")
def test_a_pause_and_continue_on_postgres(svc, tmp_path):
    import psycopg

    from loanpilot.workflow.postgres_store import PostgresStore

    url = os.environ["LOANPILOT_TEST_DATABASE_URL"]
    with psycopg.connect(url, autocommit=True) as c:
        c.execute("DROP SCHEMA IF EXISTS loanpilot CASCADE")
    _, total = uninterrupted(svc, tmp_path, "rate_change")
    tier, store, orch = rig(svc, tmp_path / "pg", 3, store=PostgresStore(url))
    case = orch.submit(EVENTS["rate_change"](svc))
    store.close()
    tier2, store2, orch2 = rig(svc, tmp_path / "pg", 10_000, store=PostgresStore(url))  # a restarted server
    assert orch2.continue_paused(case.case_id).state == WAITING and tier.asked + tier2.asked == total
