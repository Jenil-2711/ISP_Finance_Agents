"""MCP server (plan idea A, B): our tools behind one standard plug, read-only, with the same gates."""

import asyncio
import sys

import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError
from fastmcp.client.transports import StdioTransport

from loanpilot.engine_tools import build_registry
from loanpilot.mcp_server.demo_client import demo
from loanpilot.mcp_server.server import build_server, offered_tools


def run(coro):
    return asyncio.run(coro)


@pytest.fixture(scope="module")
def registry():
    r = build_registry()
    r.service.give_conversion_fee("LN00013", __import__("decimal").Decimal(0))  # the person gave it
    return r


def test_the_server_offers_every_read_only_tool_and_announces_each_as_read_only(registry):
    async def go():
        async with Client(build_server(registry)) as c:
            return await c.list_tools()
    tools = run(go())
    assert sorted(t.name for t in tools) == offered_tools(registry) and len(tools) == 25
    for t in tools:
        a = t.annotations
        assert a.read_only_hint is True and a.destructive_hint is False and a.open_world_hint is False and a.idempotent_hint is True, t.name
        assert t.description and "Returns:" in t.description, t.name  # the card's output line travels with the tool
        assert t.input_schema["type"] == "object" and t.input_schema.get("additionalProperties") is False


def test_a_call_through_mcp_gives_exactly_what_the_registry_gives(registry):
    async def go():
        async with Client(build_server(registry)) as c:
            return await c.call_tool("get_loan_overview", {"loan_id": "LN00005"})
    via_mcp = run(go()).structured_content
    direct = registry.call("get_loan_overview", {"loan_id": "LN00005"})
    assert via_mcp == direct
    assert via_mcp["status"]["months_left_projected"] == 171  # demo case DC05: 171 months, not 162


def test_the_input_gates_still_apply_through_mcp(registry):
    async def go(tool, args):
        async with Client(build_server(registry)) as c:
            return await c.call_tool(tool, args)
    for tool, args in (("get_loan_overview", {"loan_id": "LN00001", "extra": 1}), ("calculate_emi", {"principal": 1000, "annual_rate_pct": 99, "months": 12}),
                       ("get_loan_overview", {}), ("get_loan_overview", {"loan_id": "LN99999"})):
        with pytest.raises(ToolError):
            run(go(tool, args))


def test_values_only_the_person_can_give_are_not_tool_inputs_and_a_missing_one_is_refused():
    fresh = build_registry()  # the person has given nothing
    async def go():
        async with Client(build_server(fresh)) as c:
            tool = next(t for t in await c.list_tools() if t.name == "check_same_lender_repricing")
            assert "conversion_fee" not in tool.input_schema["properties"]
            return await c.call_tool("check_same_lender_repricing", {"loan_id": "LN00013"})
    with pytest.raises(ToolError, match="never assume it, not even zero"):
        run(go())


def test_the_server_cannot_decide_approve_or_move_money(registry):
    names = set(offered_tools(registry))
    assert not any(set(n.split("_")) & {"approve", "decide", "confirm", "pay", "transfer", "apply", "submit", "send", "execute"} for n in names)
    assert not {"record_loan_details", "choose_next_step"} & names  # run-state tools are for our own agents only


def test_an_impossible_result_is_refused_not_passed_on(registry, monkeypatch):
    svc = registry.service
    monkeypatch.setattr(svc, "loan_overview", lambda loan_id: {"loan_id": loan_id, "status": {"months_left_projected": 4769, "rate_now_pct": "9.4"}})
    patched = build_registry(svc)
    async def go():
        async with Client(build_server(patched)) as c:
            return await c.call_tool("get_loan_overview", {"loan_id": "LN00001"})
    with pytest.raises(ToolError, match="impossible result"):
        run(go())


def test_the_demo_client_runs_against_a_real_server_process():
    seen = run(demo())  # starts `python -m loanpilot.mcp_server` and talks to it over stdio
    assert len(seen["tools"]) == 25 and seen["all_read_only"] is True
    assert seen["dc05_months_left"] == 171 and seen["dc01_best_offer"] == "OF0211" and seen["dc01_break_even_month"] == 15
    assert "never assume it" in seen["refused_without_the_fee"]


def test_the_server_starts_with_the_documented_command():
    async def go():
        async with Client(StdioTransport(command=sys.executable, args=["-m", "loanpilot.mcp_server"])) as c:
            return len(await c.list_tools())
    assert run(go()) == 25
