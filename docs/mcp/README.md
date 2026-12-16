# LoanPilot as an MCP server

MCP (Model Context Protocol) is one standard plug for tools, like USB instead of a drawer of different chargers. A **server** offers tools, a **client** (Claude Code, Claude Desktop, or our own code) uses them, and a **tool** is one job the server can do. LoanPilot's calculation tools are offered through MCP, so an AI assistant can answer from our tested code instead of from memory.

The principle does not change: **the AI reasons, code enforces, humans decide.** The server only calculates and reports.

## What it offers

25 tools, all read-only, listed in [architecture.md](../architecture.md): loan overview, rules, rate changes, scenarios, refinance scan, prepay or invest, which loan to pay first, and more. Each has a card (name, description, inputs, what it returns). Source: `src/loanpilot/mcp_server/`.

It does **not** offer: anything that changes data, approves, decides or moves money; values only the person can give (a lender's fee, an expected return). If a tool needs one of those, it refuses and says to ask the person.

## Connect it

Install (needs Python 3.11 or newer):

```bash
pip install -e ".[mcp]"
```

Add it to Claude Code (use the full path of your Python if you use a virtual environment):

```bash
claude mcp add loanpilot -- python3 -m loanpilot.mcp_server
```

Check it, and remove it when you want to:

```bash
claude mcp list
```
```bash
claude mcp remove loanpilot
```

Then ask Claude things like: "Use the loanpilot tools: how many months does loan LN00005 really have left?" (171, not 162) or "Which switch is best for loan LN00001 and when does it break even?" (OF0211, month 15). Every number in the answer comes from a tool result.

## Try it without Claude

```bash
python3 -m loanpilot.mcp_server.demo_client
```

It starts the server, lists the tools, calls three of them, and shows a call being refused because the person has not given the lender's fee. The web app and this client use the same tool registry: write a tool once, use it everywhere.

## The safety layers

| Layer | What it does | Where |
|---|---|---|
| Read-only tools | A tool's effect is declared; anything that could change the world cannot be registered; every tool is announced to the client as read-only | `tools.py`, `mcp_server/server.py` |
| Least power | Each agent gets only the tools on its role card, built from the card in code | `role_cards.py`, `Agents/*/role-card.md` |
| Input gates | Every input is checked against a strict schema (types, ranges, no extra fields) | `tools.py` |
| Output gates | An impossible result (not a number, a negative balance, a rate over 36%, 4,769 months, or too large) is refused, never passed on | `output_gates.py` |
| Request-only, person decides | Agents propose; only a person approves, changes or rejects; an unverified proposal can only be rejected | `workflow/cases.py` |
| Untrusted text | Hidden instructions in uploads, in tool results and in values read from letters are removed before another agent sees them | `guards.py`, `untrusted.py` |
| Project permissions | The frozen dataset cannot be edited, `.env` cannot be read, force-push is blocked | `.claude/settings.json` |

Before plugging in any server, ask the five questions: who made it, can it change things, what can it see, what will it read, how do I remove it. Ours are answered in [server-card.md](server-card.md).

## Before and after

See [before-after.md](before-after.md).
