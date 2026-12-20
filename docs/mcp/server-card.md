# Server card: the LoanPilot MCP server

The five questions to ask before plugging in any MCP server, answered for ours.

| Question | Answer |
|---|---|
| **1. Who made it?** | Our team, in this repository (`src/loanpilot/mcp_server/`). It is built on the open-source FastMCP library. There is no third-party server in the chain. |
| **2. Can it change things?** | No. All 26 tools are read-only: they calculate and report. The registry refuses any tool that is not declared read-only, and a test checks that the code behind the tools never writes a file, calls out to the network or runs a program. It cannot approve, decide, apply for or move money. |
| **3. What can it see?** | Only the made-up dataset in `data/v1/` (1,000 borrowers, 1,483 loans, 16 lenders, 216 offers) and the repo's skills. No real customer data, no internet, no other files, no secrets. |
| **4. What will it read?** | IDs and numbers the client sends, checked against a strict schema (no extra fields, ranges enforced). Free text in its answers is screened for hidden instructions before the client's AI sees it (a best-effort pattern list, the same one our own agents use); flagged text is replaced and reported in a `blocked_text` field. |
| **5. How do I remove it?** | `claude mcp remove loanpilot`. It installs nothing outside the repo and runs no background process; it exists only while a client is connected. |

## What it will not do, on purpose

- Give a number that tested code did not calculate.
- Accept a value only a person can give (the lender's conversion fee, the investment return you expect): a missing one is refused, and the AI must ask the person, never assume it, not even zero (ADR 0001).
- Return an impossible result: a rate above 36%, a negative balance, thousands of months, or a result too large for a model.

## Honest limits

- It was tested with an MCP client we wrote (FastMCP) over a real server process. Connecting Claude Code uses the documented command in [README.md](README.md); we have not yet run that on a laptop.
- The news search engine (D-062) reads real news from the web, but it is **not** an MCP tool: it runs inside the web server, not this server. The 26 tools still see only the made-up data and stay closed-world.
- It serves one user on one machine over stdio. It has no login, because it exposes no secrets and changes nothing.
