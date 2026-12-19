# Agent 4: Planner

Given the decisions the borrower can make (each with options the calculation engine has priced), it recommends one option per decision and says why. It never calculates, never invents an option and never decides: it proposes, and the person decides. Code enforces that the recommendation is a priced option, is the engine's first choice under the person's goal, is not flagged ("stretched" or "not affordable"), and carries only the engine's figures: the AI's reasons are words only ([D-043, D-044](../../project-evolution/decisions.md)).

## What is in this folder

| Path | What it is |
|---|---|
| [role-card.md](role-card.md) | What it may and never does, its tools, how it is tested |
| [grilling-log.md](grilling-log.md) | The design questions, each with a suggested answer, and what the person decided |
| [spec.md](spec.md) | The specification: problem, solution, 14 user stories, decisions, tests, out of scope |
| [tickets/](tickets/) | Seven tracer-bullet tickets (01 to 07), all done |
| [prototype/](prototype/) | The throwaway prototype: three versions of the proposal screen (we chose A, "recommendation first") |
| [screenshots/](screenshots/) | Placeholder: the real screens are built in L6 |
| [reports/accuracy-report.md](reports/accuracy-report.md) | On every loan the engine prices, only the engine's first choice can be recommended (scripted stand-in for the AI) |
| [reports/review.md](reports/review.md) | The independent review: 13 findings, all fixed |
| [reports/retro.md](reports/retro.md) | The look-back on how we built it |

## Where the code, tests and data are

| What | Where |
|---|---|
| Code | `src/loanpilot/agents/planner/` (`planner.py` the agent, `ranking.py` the engine's ranking, `planner_eval.py` accuracy); shared pieces in `src/loanpilot/agents/common.py` |
| Tests | `tests/agents/planner/` (`test_planner.py`, `test_ranking.py`, `test_planner_accuracy.py`) |
| Data | none of its own: it reads what the Scenario agent priced, and dataset v1 through the engine's tools |
| Shared words and decisions | `GLOSSARY.md`, `docs/adr/`, `project-evolution/decisions.md` (D-039, D-043) |

## Run it

```bash
pip install -e ".[dev,web,mcp]"
python3 -m pytest -q tests/agents/planner
python -m loanpilot.agents.planner.planner_eval
```

The second command rebuilds the accuracy report (about 25 seconds). With no live AI connected, the tests use a scripted stand-in. There is no screen for this agent yet: its screens (4 to 8) are built in L6.

## Honest limits

- Tested with a scripted stand-in for the AI. Whether the live AI picks the engine's choice without being corrected is plan item 4.6.
- DC01, DC02 and DC06 (refinance) wait for the Refinance Monitor (4.4).
- "Stretched" is treated as flagged, like "not affordable" (confirmed with the project owner on 18 Dec).
- Wired into the orchestrator (`workflow/orchestrator.py`) and the backend (19 Dec, on scripted stand-ins); no screen of its own yet (L6).

## Next

The Refinance Monitor (4.4) feeds it the refinance cases; connect the live AI and measure it.
