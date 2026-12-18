# Agent 4: Planner

Given the decisions the borrower can make (each with options the calculation engine has priced), it recommends one option per decision and says why. It never calculates, never invents an option, and never decides: it proposes, and the person decides. Code enforces that the recommendation is a priced option, is the engine's first choice under the person's goal, is not flagged, and quotes only the engine's figures.

| Path | What it is |
|---|---|
| [role-card.md](role-card.md) | What it may and never does, its tools, how it is tested |
| [spec.md](spec.md) | The specification: problem, 14 user stories, decisions, tests, out of scope |
| [tickets/](tickets/) | Five tickets (01 to 05), all done |
| [reports/accuracy-report.md](reports/accuracy-report.md) | On every loan only the engine's first choice can be recommended (scripted stand-in for the AI) |
| [reports/retro.md](reports/retro.md) | The look-back |

## Where the code and tests are

| What | Where |
|---|---|
| Code | `src/loanpilot/agents/planner/` (`ranking.py`, `agent.py`, `planner_eval.py`); shared pieces in `src/loanpilot/agents/common.py` |
| Tests | `tests/agents/planner/` (`test_ranking.py`, `test_planner.py`) |

## How it works

1. The Scenario agent's priced options (and the loan-order tool) become **decisions**; the standard scenario rows are stress tests and are not decisions.
2. Code ranks each decision under the goal (default: lowest total cost, and it says so) and sets aside flagged options ("stretched", "not affordable").
3. The AI calls `record_recommendation` with an option id and short reasons. Code refuses anything but the engine's first choice, and any figure that is not the engine's.
4. The AI chooses the next step with `choose_next_step`; code accepts only what the route allows.
5. Code ends the run as `ready`, `needs_information`, `wants_more_options` or `handed_over`.

Run the tests: `python3 -m pytest -q tests/agents/planner`. Rebuild the report: `python -m loanpilot.agents.planner.planner_eval`.

## Honest limits

- Tested with a scripted stand-in for the AI. Whether the live AI picks the engine's choice without being corrected is plan item 4.6.
- DC01, DC02 and DC06 (refinance) wait for the Refinance Monitor (4.4).
- Not wired into the orchestrator (L5) or the interface (L6).
- "Stretched" is treated as flagged, like "not affordable" (confirmed with the project owner on 18 Dec).
