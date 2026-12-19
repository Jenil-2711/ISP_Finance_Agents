# Agent 3: Scenario

When something changes (a rate hike, an income change, a bonus, a "what if" question), it sets up the options the event needs, and any change the person asks to try, and has the calculation engine price each one. It never calculates, never picks the best option (the Planner does) and never assumes a value only the borrower can give: the investment return, a bonus amount, a new income or a fixed rate ([ADR 0001](../../docs/adr/0001-never-assume-a-missing-value.md)). Code builds the table of priced options from the engine's own results, so every figure equals the engine's.

## What is in this folder

| Path | What it is |
|---|---|
| [role-card.md](role-card.md) | What it may and never does, its tools, how it is tested |
| [grilling-log.md](grilling-log.md) | The design questions, each with a suggested answer, and what the person decided |
| [spec.md](spec.md) | The specification: problem, solution, 14 user stories, decisions, tests, out of scope |
| [tickets/](tickets/) | Seven tracer-bullet tickets (01 to 07), all done |
| [prototype/](prototype/) | The throwaway prototype: three versions of the comparison screen (we chose A, "one table") |
| [screenshots/](screenshots/) | Placeholder: the real screen is built in L6 |
| [reports/accuracy-report.md](reports/accuracy-report.md) | All 1,483 loans, 11,188 options: every one equals the engine's figures (scripted stand-in for the AI) |
| [reports/review.md](reports/review.md) | The independent review: 8 findings and one extra, all fixed |
| [reports/retro.md](reports/retro.md) | The look-back on how we built it |

## Where the code, tests and data are

| What | Where |
|---|---|
| Code | `src/loanpilot/agents/scenario/` (`scenario.py` the agent, `scenario_eval.py` accuracy); shared pieces in `src/loanpilot/agents/common.py` |
| Tests | `tests/agents/scenario/` (`test_scenario.py`, `test_scenario_accuracy.py`); the tool and engine tests are in `tests/test_engine_tools.py` |
| Data | none of its own: it reads dataset v1 through the engine's tools |
| Shared words and decisions | `GLOSSARY.md`, `docs/adr/`, `project-evolution/decisions.md` (D-042) |

## Run it

```bash
pip install -e ".[dev,web,mcp]"
python3 -m pytest -q tests/agents/scenario
python -m loanpilot.agents.scenario.scenario_eval
```

The second command rebuilds the accuracy report (about 70 seconds). With no live AI connected, the tests use a scripted stand-in. There is no screen for this agent yet: its screens (4 to 8) are built in L6.

## Honest limits

- Tested with a scripted stand-in for the AI. Which scenarios the live AI chooses for an event is not measured yet (plan item 4.6).
- Only four kinds of own change (EMI in rupees or percent, a benchmark move from a date, income percent); anything else is a later idea.
- Wired into the orchestrator (`workflow/orchestrator.py`) and the backend (19 Dec, on scripted stand-ins); no screen of its own yet (L6).

## Next

Connect the live AI and measure it; build the real screen (L6); then the orchestrator, which decides when to run it.
