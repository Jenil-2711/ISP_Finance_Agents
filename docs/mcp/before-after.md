# Before and after: what MCP and the workshop ideas changed in LoanPilot

Measured on 16 December 2026. Tests went from 596 to 628.

| Area | Before | After |
|---|---|---|
| **How the tools can be used** | Only by our own agents, through a private registry. Nothing outside the project could use them. | The same 25 tools are also offered through MCP, so Claude Code, Claude Desktop or our own code can use them with one command. One registry, many front ends. |
| **Tool cards** | Name, description, input rules and skill. No statement of what comes back. | Every card has an output line ("Returns: ..."), and it travels to the AI and to MCP clients. 25 of 25. |
| **Read-only** | True in practice, checked only by a loose name test. | Declared on each tool, enforced at registration (a tool that could change anything is refused), announced to clients as read-only, and tested. |
| **Input gates** | Strict schemas on every input. | Unchanged, plus the person-only values (a lender's fee, an expected return) are not inputs at all, so an agent cannot guess them. |
| **Output gates** | None. A tool's result went straight to the agent; only the final explanation was number-checked. | An impossible result is refused before the agent sees it: not a number, a negative balance, a rate above 36%, more than 1,200 months, or over 40,000 characters. Checked for false refusals across 1,624 calls on 161 loans: none. |
| **Least power** | Each agent's tool list was written in its role card and passed by hand. | Each agent's registry is built from its role card in code. A call outside the card is refused. Tested for all five agents. |
| **Prompt injection** | Uploaded letters were screened. Text inside tool results and values read from a letter were not. | Every string in a tool result and in a reported field is screened. Flagged text is replaced, logged and shown as a "blocked" event; a flagged letter field goes back to the borrower. |
| **Vetting a server** | No checklist. | A five-question server card (who made it, can it change things, what it sees, what it reads, how to remove it). |
| **Project permissions** | None. | `.claude/settings.json` blocks edits to the frozen datasets, reading `.env`, force-push and hard reset. |
| **Demo story for the Expo** | The web screen only. | The web screen, plus Claude answering from our tools through MCP (for example "171 months left, not 162", "switch pays, breaks even in month 15"), with the safety layers visible. |
| **Tests** | 596 | 628 (8 for the MCP server, 24 for the safety layers) |

## What did not change

The principle: the AI reasons, code enforces, humans decide. No agent calculates, and only a person approves. MCP is a better plug for the same safe tools, not a new power.
