"""The MCP server: every read-only LoanPilot tool, with its card, behind the same gates as our own agents.

Each call goes through `ToolRegistry.call`, so the input schema is checked, the output gates refuse an
impossible result, and nothing runs that the registry does not hold. A tool is offered only if its
effect is read-only, and every tool is announced to the client as read-only, not destructive and closed-world.
"""

import json
from typing import Any

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError as McpToolError
from fastmcp.tools import Tool
from fastmcp.tools.base import ToolResult
from pydantic import Field

from ..engine_tools import build_registry
from ..tools import ToolError, ToolRegistry
from ..untrusted import screen_values

SERVER_NAME = "loanpilot"
INSTRUCTIONS = (
    "LoanPilot's calculation tools for Indian home, car, education, personal and business loans. All data is made up. "
    "Every tool is read-only: it calculates and reports, and changes nothing. Every number comes from tested code, never from you. "
    "Values only the person can give (a lender's conversion fee, the return they expect from investing) are not tool inputs: "
    "if a tool says one is missing, ask the person and never assume it, not even zero. "
    "You may propose; the person decides."
)


class RegistryTool(Tool):
    """One registry tool, shown to MCP clients. The registry does the checking and the work."""

    registry: Any = Field(default=None, exclude=True)

    async def run(self, arguments: dict[str, Any]) -> ToolResult:
        try:
            out = self.registry.call(self.name, arguments)
        except ToolError as exc:
            raise McpToolError(str(exc)) from exc
        found: list[dict] = []
        if not self.registry._tools[self.name].trusted_text:
            out, found = screen_values(out)  # text aimed at the AI inside a result is removed, as in our own runtime
        body = out if isinstance(out, dict) else {"result": out}
        if found:
            body = {**body, "blocked_text": found}
        return ToolResult(content=json.dumps(body), structured_content=body)


def offered_tools(registry: ToolRegistry) -> list[str]:
    """The tools this server offers: read-only ones only."""
    return [n for n in registry.names() if registry._tools[n].effect == "read_only"]


def build_server(registry: ToolRegistry | None = None) -> FastMCP:
    registry = registry or build_registry()
    server = FastMCP(SERVER_NAME, instructions=INSTRUCTIONS)
    for name in offered_tools(registry):
        t = registry._tools[name]
        server.add_tool(RegistryTool(
            name=t.name, description=t.full_description(), parameters=t.input_schema, registry=registry,
            annotations={"title": t.name.replace("_", " "), "readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
            tags={"read-only", f"skill:{t.skill}"} if t.skill else {"read-only"}))
    return server


def main() -> None:
    """Start the server on stdio (the way Claude Code and Claude Desktop connect to a local server)."""
    build_server().run(show_banner=False)


if __name__ == "__main__":
    main()
