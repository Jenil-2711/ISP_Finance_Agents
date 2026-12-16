"""Our own product code using the same tools through MCP (the workshop's `product.py` idea).

Run: python -m loanpilot.mcp_server.demo_client
It starts the LoanPilot MCP server, lists its tools, calls three of them (a loan, a refinance scan, a refused call)
and prints what came back. The web app and this client share one tool registry: write a tool once, use it everywhere.
"""

import asyncio
import json
import sys

from fastmcp import Client
from fastmcp.client.transports import StdioTransport
from fastmcp.exceptions import ToolError


def transport() -> StdioTransport:
    return StdioTransport(command=sys.executable, args=["-m", "loanpilot.mcp_server"])


async def demo() -> dict:
    """Run the demo and return what it saw (the same dict the tests check)."""
    seen: dict = {}
    async with Client(transport()) as client:
        tools = await client.list_tools()
        seen["tools"] = sorted(t.name for t in tools)
        seen["all_read_only"] = all(t.annotations and t.annotations.read_only_hint for t in tools)
        loan = await client.call_tool("get_loan_overview", {"loan_id": "LN00005"})  # demo case DC05
        seen["dc05_months_left"] = loan.structured_content["status"]["months_left_projected"]
        scan = await client.call_tool("scan_better_offers", {"loan_id": "LN00001", "top": 1})  # demo case DC01
        best = scan.structured_content["scan"]["candidates"][0]
        seen["dc01_best_offer"] = best["offer_id"]
        seen["dc01_break_even_month"] = best["break_even"]["break_even_month"]
        try:
            await client.call_tool("check_same_lender_repricing", {"loan_id": "LN00013"})
        except ToolError as exc:
            seen["refused_without_the_fee"] = str(exc)
    return seen


def main() -> None:
    seen = asyncio.run(demo())
    print(f"{len(seen['tools'])} tools offered, all read-only: {seen['all_read_only']}")
    print(f"DC05 (loan LN00005): {seen['dc05_months_left']} months left at today's rates")
    print(f"DC01 (loan LN00001): best switch {seen['dc01_best_offer']}, breaks even in month {seen['dc01_break_even_month']}")
    print("A call that needs a value only the person can give was refused:")
    print("  " + seen["refused_without_the_fee"])
    print(json.dumps({"ok": True}))


if __name__ == "__main__":
    main()
