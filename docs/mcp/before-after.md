# Before and after: what MCP and the workshop ideas changed in LoanPilot

Measured on 16 December 2026. Tests went from 596 to 702, after an independent review of this work found gaps that were fixed.

| Area | Before | After |
|---|---|---|
| **How the tools can be used** | Only by our own agents, through a private registry. Nothing outside the project could use them. | The same 25 tools are also offered through MCP, so Claude Code, Claude Desktop or our own code can use them with one command. One registry, many front ends. |
| **Tool cards** | Name, description, input rules and skill. No statement of what comes back. | Every card has an output line ("Returns: ..."), and it travels to the AI and to MCP clients. 25 of 25. |
| **Read-only** | True in practice, checked only by a loose name test. | Declared on each tool, enforced at registration, announced to clients as read-only, and a test checks that the code behind the tools never writes a file, calls out or runs a program. |
| **Input gates** | Strict schemas on every input. | The same, plus NaN and infinity are refused at the door, and the person-only values (a lender's fee, an expected return) are not inputs at all, so an agent cannot guess them. |
| **Output gates** | None. A tool's result went straight to the agent; only the final explanation was number-checked. | An impossible result is refused before the agent sees it: not a number, a negative balance or EMI, a rate or charge over 36%, more than 1,200 months, an absurdly large number, or over 40,000 characters. Checked on every loan and borrower: 14,959 tool calls, none wrongly refused. |
| **Least power** | Each agent's tool list was written in its role card and passed by hand. | A run started for an agent gets exactly the tools on its role card. A call outside the card is refused, and a typo in a card is an error. Tested for all five agents, and the Document Reader runs this way. |
| **Prompt injection** | Uploaded letters were screened. Text inside tool results and values read from a letter were not. | Text in tool results (our runtime and the MCP server) and in reported letter fields is screened. Flagged text is replaced, logged and shown as a "blocked" event; a flagged letter field goes back to the borrower. The screen also catches look-alike letters, spaced-out letters and text split over fields. It is best-effort, not a guarantee. |
| **Vetting a server** | No checklist. | A five-question server card (who made it, can it change things, what it sees, what it reads, how to remove it). |
| **Project permissions** | None. | `.claude/settings.json` blocks the file tools from editing the frozen datasets or reading `.env` files, and blocks common shell shortcuts, force-push and hard reset (a guard rail, not a sandbox). |
| **Demo story for the Expo** | The web screen only. | The web screen, plus Claude answering from our tools through MCP (for example "171 months left, not 162", "switch pays, breaks even in month 15"), with the safety layers visible. |
| **Tests** | 596 | 702 (8 for the MCP server, 98 for the safety layers, and the rest for the foundations built the same day) |

## What did not change

The principle: the AI reasons, code enforces, humans decide. No agent calculates, and only a person approves. MCP is a better plug for the same safe tools, not a new power.
