# 008. MCP server and tool-safety layers

**Date and day:** 16 December 2026, Day 6
**Pull request:** see the pull request that adds this entry

## What changed

- **MCP server** (`src/loanpilot/mcp_server/`): the 25 read-only tools offered through MCP, plus a demo client. Run: `python3 -m loanpilot.mcp_server`.
- **Read-only tools, formally:** each tool declares its effect; the registry refuses anything that could change the world.
- **Tool cards** now have an output line (the `Returns:` text) on all 25 tools.
- **Output gates** (`output_gates.py`): an impossible or oversized tool result is refused before the agent sees it.
- **Least power:** each agent's tool list is built from its role card (`role_cards.py`).
- **Untrusted text** (`untrusted.py`): hidden instructions inside tool results and reported values are removed and logged.
- **Docs:** `docs/mcp/` (how to connect, five-question server card, before and after), architecture updated.
- **Permissions:** `.claude/settings.json` protects the frozen data and `.env`.
- **Structure:** the case and routing code moved into its own folder, `src/loanpilot/workflow/`.

## Why

A workshop on tools and MCP showed that an AI can only talk until it has tools, and that the safe way is a small set of well-described, limited tools with gates on what goes in and what comes out. Most of that we already did. This adds the missing parts and the standard plug.

## How to reproduce

```bash
pip install -e ".[dev,web,mcp]"
python3 -m pytest -q
python3 -m loanpilot.mcp_server.demo_client
```

## Result

- 628 tests pass (596 before).
- No false refusals by the output gates across 1,624 tool calls on 161 loans.
- Not adopted: Playwright MCP and payment or trading servers, because they act in the world.
