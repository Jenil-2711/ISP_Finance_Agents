# Agent 3: Scenario

When something changes (a rate hike, an income change, a bonus, a "what if" question), it sets up the options the event needs and has the calculation engine price each one. It never calculates, never picks the best option and never assumes a value only the borrower can give (the investment return, a bonus amount, a new income).

| Path | What it is |
|---|---|
| [role-card.md](role-card.md) | What it may and never does, its tools, how it is tested |
| [spec.md](spec.md) | The specification: problem, 12 user stories, decisions, tests, out of scope |
| [tickets/](tickets/) | Five tickets (01 to 05), all done |
| [reports/accuracy-report.md](reports/accuracy-report.md) | Every option on all 1,483 loans equals the engine's figures (scripted stand-in for the AI) |
| [reports/retro.md](reports/retro.md) | The look-back |

## Where the code and tests are

| What | Where |
|---|---|
| Code | `src/loanpilot/agents/scenario/` (`agent.py`, `scenario_eval.py`) |
| Tests | `tests/agents/scenario/test_scenario.py` |

## How it works

1. `ScenarioRequest` carries the event, the borrower, the loan and the numbers the person gave.
2. The runtime gives the AI exactly the nine role-card tools; code refuses another borrower's loan and any amount, income or fixed rate the person did not give.
3. The AI chooses which tools to run. Code builds the options table from the tool results.
4. Code, not the AI, ends the run as `ready`, `needs_information` (stop and ask) or `handed_over`.
5. The AI's short note stays only if every number in it is an engine figure.

Run the tests: `python3 -m pytest -q tests/agents/scenario`. Rebuild the report: `python -m loanpilot.agents.scenario.scenario_eval`.

## Honest limits

- Tested with a scripted stand-in for the AI. Which scenarios the live AI chooses for an event is not measured yet (plan item 4.6).
- The standard scenario set (benchmark ±0.25 and ±0.50 points, income -20%, EMI +10%) is still the proposed default.
- The agent is not yet wired into the orchestrator (L5) or the interface (L6).
