"""Plan item 1.4: the case state machine. The rules are enforced in code."""

import json

import pytest

from loanpilot.workflow.cases import (
    APPROVED, ANALYSING, CHANGED, EVENT_TYPES, FAILED, HANDED_OVER, NEW, REJECTED, TRANSITIONS, WAITING, Case, CaseError, Proposal,
)

OPTIONS = ("keep the EMI", "keep the end date", "a mix")


def waiting(verified=True) -> Case:
    c = Case("C1", "B0005", "rate_change", "LN00005")
    c.start()
    c.propose(Proposal(OPTIONS, "keep the end date", "Raising the EMI keeps your end date.", verified))
    return c


def test_the_happy_path_new_to_approved_records_every_step():
    c = waiting()
    assert c.state == WAITING
    d = c.decide("approve", "person")
    assert c.state == APPROVED and c.is_closed and d["chosen"] == "keep the end date" and d["recommended"] == "keep the end date"
    assert [(t.from_state, t.to_state, t.by) for t in c.history] == [(NEW, ANALYSING, "system"), (ANALYSING, WAITING, "agent"), (WAITING, APPROVED, "person")]


def test_an_agent_can_never_approve_change_or_reject():
    for outcome in ("approve", "change", "reject"):
        c = waiting()
        for actor in ("agent", "system"):
            with pytest.raises(CaseError, match="only a person"):
                c.decide(outcome, actor, chosen="a mix", reason="because")
        assert c.state == WAITING


def test_a_proposal_whose_numbers_were_not_verified_cannot_be_approved():
    c = waiting(verified=False)
    with pytest.raises(CaseError, match="not verified"):
        c.decide("approve", "person")
    assert c.state == WAITING
    c.decide("reject", "person", reason="the numbers were not checked")  # rejecting is always possible
    assert c.state == REJECTED


def test_a_change_must_name_a_shown_option_or_give_a_reason():
    c = waiting()
    with pytest.raises(CaseError):
        c.decide("change", "person")
    with pytest.raises(CaseError):
        c.decide("change", "person", chosen="invest it all")  # not shown, no reason
    d = c.decide("change", "person", chosen="a mix")
    assert c.state == CHANGED and d["chosen"] == "a mix"
    c2 = waiting()
    c2.decide("change", "person", chosen="pay off half now", reason="I got a bonus")
    assert c2.state == CHANGED


def test_a_rejection_needs_a_reason():
    c = waiting()
    with pytest.raises(CaseError, match="reason"):
        c.decide("reject", "person")
    c.decide("reject", "person", reason="not now")
    assert c.state == REJECTED and c.decision["chosen"] == "rejected"


def test_a_decision_is_final_and_cannot_be_made_twice():
    c = waiting()
    c.decide("approve", "person")
    for outcome in ("approve", "reject", "change"):
        with pytest.raises(CaseError, match="already been decided"):
            c.decide(outcome, "person", chosen="a mix", reason="x")
    with pytest.raises(CaseError):
        c.hand_over("why")


def test_no_decision_without_a_waiting_proposal():
    c = Case("C2", "B0001", "bonus")
    with pytest.raises(CaseError, match="no proposal"):
        c.decide("approve", "person")
    c.start()
    with pytest.raises(CaseError, match="no proposal"):
        c.decide("approve", "person")


def test_illegal_jumps_are_refused():
    c = Case("C3", "B0001", "bonus")
    with pytest.raises(CaseError):
        c.propose(Proposal(OPTIONS, "a mix", "x", True))  # new -> waiting is not allowed
    c.start()
    with pytest.raises(CaseError):
        c.start()  # already analysing
    with pytest.raises(CaseError, match="comes from the agents"):
        c.propose(Proposal(OPTIONS, "a mix", "x", True), by="person")


def test_hand_over_then_resume_continues_from_the_checkpoint():
    c = Case("C4", "B0001", "letter_uploaded")
    c.start()
    c.hand_over("the letter does not state the tenure", checkpoint_id="CP-0001")
    assert c.state == HANDED_OVER and c.checkpoint_id == "CP-0001" and not c.is_closed
    with pytest.raises(CaseError):
        c.decide("approve", "person")
    c.resume()
    assert c.state == ANALYSING and "CP-0001" in c.history[-1].note
    with pytest.raises(CaseError):
        c.resume()  # only a handed-over case resumes


def test_a_hand_over_must_say_why():
    c = Case("C5", "B0001", "bonus")
    with pytest.raises(CaseError):
        c.hand_over("  ")


def test_failed_is_final():
    c = Case("C6", "B0001", "bonus")
    c.start()
    c.fail("the engine refused")
    assert c.state == FAILED and c.is_closed
    with pytest.raises(CaseError):
        c.resume()


def test_unknown_event_actor_and_proposal_are_refused():
    with pytest.raises(CaseError):
        Case("C7", "B0001", "lottery")
    with pytest.raises(CaseError):
        Proposal(OPTIONS, "something else", "x", True)
    with pytest.raises(CaseError):
        Proposal((), "x", "x", True)
    c = Case("C8", "B0001", "bonus")
    with pytest.raises(CaseError, match="unknown actor"):
        c.start(by="robot")


def test_every_event_type_can_start_a_case_and_the_table_has_no_dead_state_names():
    for e in EVENT_TYPES:
        assert Case("X", "B0001", e).state == NEW
    states = set(TRANSITIONS)
    assert all(t in states for targets in TRANSITIONS.values() for t in targets)


def test_a_case_survives_saving_and_loading_exactly():
    c = waiting()
    c.decide("change", "person", chosen="a mix", reason="I prefer the middle")
    d = json.loads(json.dumps(c.to_dict()))
    again = Case.from_dict(d)
    assert again.to_dict() == c.to_dict() and again.state == CHANGED and again.decision["chosen"] == "a mix"
    h = Case("C9", "B0002", "bonus")
    h.start()
    h.hand_over("check", "CP-1")
    assert Case.from_dict(json.loads(json.dumps(h.to_dict()))).to_dict() == h.to_dict()


# ---------------------------------------------------------------- review findings (16 Dec 2026)
import copy

from loanpilot.guards import NumberCheck, verify_numbers


def saved_decided(outcome="approve", **kw) -> dict:
    c = waiting()
    c.decide(outcome, "person", **kw)
    return json.loads(json.dumps(c.to_dict()))


def test_a_forged_saved_case_is_refused_not_trusted():
    forged_states = [
        {"case_id": "X", "borrower_id": "B1", "event_type": "bonus", "state": "approved", "decision": None, "history": [], "proposal": None},
        {"case_id": "X", "borrower_id": "B1", "event_type": "bonus", "state": "bogus", "history": []},
        {"case_id": "X", "borrower_id": "B1", "event_type": "bonus", "state": "new", "history": [], "decision": {"outcome": "approve"}},
    ]
    for d in forged_states:
        with pytest.raises(CaseError):
            Case.from_dict(d)


def test_numbers_verified_must_really_be_true_or_false():
    for bad in ("false", "no", 0, 1, None):
        with pytest.raises(CaseError, match="true or false"):
            Proposal(OPTIONS, "a mix", "x", bad)
    d = waiting().to_dict()
    d["proposal"]["numbers_verified"] = "false"  # a string that would have counted as True
    with pytest.raises(CaseError):
        Case.from_dict(d)


def test_tampering_with_a_saved_decision_is_caught():
    good = saved_decided()
    assert Case.from_dict(good).state == APPROVED  # the untouched copy loads
    for edit in (
        lambda d: d.update(state="rejected"),                      # state no longer matches history
        lambda d: d["history"][-1].update(by="agent"),             # decided by an agent
        lambda d: d["decision"].update(chosen="something else"),   # chosen is not the recommendation
        lambda d: d["proposal"].update(numbers_verified=False),    # approved but not verified
        lambda d: d.update(history=d["history"][:-1]),             # history missing the decision
        lambda d: d["history"][1].update(**{"from": "approved"}),  # a jump the table forbids
        lambda d: d.update(proposal=None),
    ):
        d = copy.deepcopy(good)
        edit(d)
        with pytest.raises(CaseError):
            Case.from_dict(d)


def test_a_saved_rejection_without_a_reason_is_refused():
    d = saved_decided("reject", reason="not now")
    d["decision"]["reason"] = ""
    with pytest.raises(CaseError):
        Case.from_dict(d)


def test_an_unverified_proposal_can_only_be_rejected_not_changed():
    c = waiting(verified=False)
    for outcome in ("approve", "change"):
        with pytest.raises(CaseError, match="not verified"):
            c.decide(outcome, "person", chosen="keep the end date", reason="my choice")
    assert c.state == WAITING
    c.decide("reject", "person", reason="numbers not checked")
    assert c.state == REJECTED


def test_rejected_is_reserved_and_not_a_valid_change_or_option():
    c = waiting()
    with pytest.raises(CaseError):
        c.decide("change", "person", chosen="rejected", reason="x")
    with pytest.raises(CaseError, match="reserved"):
        Proposal(("a", "rejected"), "a", "x", True)


def test_a_proposal_built_from_the_number_checker_takes_its_result():
    ok = verify_numbers("Your EMI is Rs 31,361.24.", money=["31361.24"])
    bad = verify_numbers("Your EMI is Rs 31,361.", money=["31361.24"])
    assert Proposal.from_number_check(OPTIONS, "a mix", "x", ok).numbers_verified is True
    assert Proposal.from_number_check(OPTIONS, "a mix", "x", bad).numbers_verified is False
