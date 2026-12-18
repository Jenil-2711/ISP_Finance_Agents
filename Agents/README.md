# Agents

LoanPilot has five agents. Each one has a folder here for everything about it that is not code, and a package for its code.

| # | Agent | Job | Status | Folder |
|---|---|---|---|---|
| 1 | **Document Reader** | Reads a sanction-letter PDF and shows the loan details, with proof, for the borrower to confirm | Built (demo reader; live AI not yet connected) | [document-reader/](document-reader/README.md) |
| 2 | Refinance Monitor | Watches for rate changes, income changes, bonuses and better offers | Planned (role card written) | [refinance-monitor/role-card.md](refinance-monitor/role-card.md) |
| 3 | Scenario | Sets up the "what if" options and has the calculation engine price them | Built (scripted AI stand-in; live AI not yet connected) | [scenario/](scenario/README.md) |
| 4 | Planner | Picks the best option and proposes it | Built (scripted AI stand-in; live AI not yet connected; refinance cases wait for agent 2) | [planner/](planner/README.md) |
| 5 | Explainer | Explains the proposal in plain words, using only the engine's figures | Planned (role card written) | [explainer/role-card.md](explainer/role-card.md) |

The tools the agents use are also offered through MCP: see [docs/mcp](../docs/mcp/README.md).

The calculation engine (`src/loanpilot/engine/`) does every calculation. No agent does any maths. A person decides.

## Where things live

| What | Where |
|---|---|
| Spec, tickets, prototype, screenshots, reports, Roast Room, reflection | `Agents/<agent-slug>/` |
| Code | `src/loanpilot/agents/<agent_name>/` |
| Tests | `tests/agents/<agent_name>/` |
| Sample data (for example the 60 sample letters) | `data/` |
| Scripts, such as screenshot tools | `scripts/` |
| Shared words and decisions | `GLOSSARY.md` and `docs/adr/` at the repository root |

## Adding the next agent

Follow the same seven steps (grill, prototype, spec, tickets, build, review, look back). Create `Agents/<agent-slug>/` with `spec.md`, `tickets/`, `prototype/`, `reports/` and `screenshots/`, and put the code and tests in the matching `agents/` sub-folders. The Document Reader folder is the worked example.
