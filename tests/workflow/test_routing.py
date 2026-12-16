"""Decision D-039: agents choose the route; code enforces what is allowed."""

import pytest

from loanpilot.workflow.cases import EVENT_TYPES
from loanpilot.workflow.routing import (
    ALLOWED_NEXT, APPROVAL, EXPLAINER, HANDOVER, MAX_REFUSALS, MAX_STEPS, MONITOR, NUMBER_CHECK, PLANNER, SCENARIO, START, STEPS, Route, RouteError, route_tool,
)


def happy(event="rate_change") -> Route:
    r = Route(event)
    for s in (MONITOR, SCENARIO, PLANNER, EXPLAINER, NUMBER_CHECK):
        r.choose(s)
    r.record_number_check(True)
    return r


def test_the_happy_route_reaches_approval_only_through_the_explainer_and_a_passed_number_check():
    r = happy()
    assert APPROVAL in r.allowed_next() and not r.can_propose()
    r.choose(APPROVAL)
    assert r.can_propose() and r.is_over and r.allowed_next() == ()


def test_the_agent_cannot_skip_the_explainer_or_the_number_check():
    for jump_from, steps in ((PLANNER, (MONITOR, SCENARIO, PLANNER)), (EXPLAINER, (MONITOR, SCENARIO, PLANNER, EXPLAINER))):
        r = Route("rate_change")
        for s in steps:
            r.choose(s)
        with pytest.raises(RouteError):
            r.choose(APPROVAL)  # straight to the person from the planner or the explainer
        assert APPROVAL not in r.allowed_next()


def test_a_failed_number_check_cannot_open_approval_and_sends_the_text_back():
    r = Route("rate_change")
    for s in (MONITOR, SCENARIO, PLANNER, EXPLAINER, NUMBER_CHECK):
        r.choose(s)
    r.record_number_check(False)
    assert APPROVAL not in r.allowed_next() and EXPLAINER in r.allowed_next()
    with pytest.raises(RouteError):
        r.choose(APPROVAL)


def test_three_tries_at_the_explainer_then_only_a_hand_over_is_left():
    r = Route("bonus")
    for s in (MONITOR, SCENARIO, PLANNER):
        r.choose(s)
    for _ in range(3):
        r.choose(EXPLAINER)
        r.choose(NUMBER_CHECK)
        r.record_number_check(False)
    assert r.allowed_next() == (HANDOVER,)


def test_the_route_cannot_loop_forever():
    r = Route("rate_change")
    r.choose(MONITOR)
    steps = 1
    while not r.is_over:
        options = [s for s in r.allowed_next() if s != HANDOVER] or [HANDOVER]
        r.choose(options[0])
        steps += 1
        assert steps <= MAX_STEPS
    assert r.is_over


def test_a_number_check_result_only_counts_right_after_the_check():
    r = Route("rate_change")
    r.choose(MONITOR)
    with pytest.raises(RouteError):
        r.record_number_check(True)
    assert not r.number_check_passed


def test_each_event_starts_only_where_it_fits():
    for e in EVENT_TYPES:
        r = Route(e)
        assert set(r.allowed_next()) <= set(START[e]) | {HANDOVER}
    assert Route("letter_uploaded").allowed_next() == ("document_reader",)
    assert Route("rate_change").allowed_next() == (MONITOR,)
    with pytest.raises(RouteError):
        Route("rate_change").choose(EXPLAINER)
    with pytest.raises(RouteError):
        Route("lottery")


def test_the_letter_route_goes_reader_then_the_borrowers_confirmation():
    r = Route("letter_uploaded")
    r.choose("document_reader")
    assert set(r.allowed_next()) == {APPROVAL, HANDOVER}
    r.choose(APPROVAL)
    assert r.can_propose()


def test_three_refused_steps_hand_the_case_over():
    r = Route("rate_change")
    for i in range(MAX_REFUSALS - 1):
        with pytest.raises(RouteError):
            r.choose("telepathy")
    with pytest.raises(RouteError, match="handed over"):
        r.choose(APPROVAL)
    assert r.current == HANDOVER and r.is_over


def test_a_handover_is_always_available_until_the_route_is_over():
    r = Route("rate_change")
    for s in (MONITOR, SCENARIO, PLANNER):
        assert HANDOVER in r.allowed_next() or not r.steps
        r.choose(s)
    r.choose(HANDOVER)
    assert r.is_over and r.allowed_next() == ()
    with pytest.raises(RouteError):
        r.choose(EXPLAINER)


def test_the_planner_may_ask_the_scenario_agent_for_more_options_a_limited_number_of_times():
    r = Route("rate_change")
    for s in (MONITOR, SCENARIO, PLANNER, SCENARIO, PLANNER, SCENARIO, PLANNER):
        r.choose(s)
    assert SCENARIO not in r.allowed_next()  # the third scenario run was the last
    assert EXPLAINER in r.allowed_next()
    with pytest.raises(RouteError):
        r.choose(SCENARIO)


def test_the_route_tool_reports_refusals_to_the_agent_instead_of_crashing():
    r = Route("rate_change")
    tool = route_tool(r)
    ok = tool.fn(next_step=MONITOR, reason="a rate change")
    assert ok["accepted"] and SCENARIO in ok["allowed_next"]
    bad = tool.fn(next_step=APPROVAL, reason="skip ahead")
    assert not bad["accepted"] and "allowed" in bad and r.current == MONITOR
    from loanpilot.tools import ToolRegistry
    reg = ToolRegistry([tool])
    assert reg.call("choose_next_step", {"next_step": "planner", "reason": "x"})["accepted"]
    from loanpilot.tools import ToolError
    with pytest.raises(ToolError):
        reg.call("choose_next_step", {"next_step": "nonsense", "reason": "x"})  # not in the schema's enum
