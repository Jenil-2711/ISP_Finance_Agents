# 013. One structure for every agent, and independent reviews of Scenario and Planner

**Date and day:** 18 December 2026, Day 8
**Pull request:** none yet

## What changed

- **Structure:** the Scenario agent and the Planner now follow the Document Reader's layout: the main module named for the job (`scenario.py`, `planner.py`, as `reader.py` is), accuracy tests in their own file, a `README.md` with the same sections, and the same folder: `grilling-log.md`, `spec.md`, `tickets/`, `prototype/`, `screenshots/`, `reports/` (accuracy report, review, look-back). `roast-room/` and `reflection/` stay with agent 1: they were its submission tasks.
- **Grilling:** a full grilling for each agent. Corrections: the person's own what-ifs (four forms), no AI note in the Scenario agent, the Planner enforces the engine's first choice and skips the refinance cases until the Monitor exists, reasons in words only.
- **Prototypes:** a throwaway prototype for each (three versions, real figures); the person chose version A for both.
- **Independent reviews:** two reviewers, 21 confirmed findings in all, every one fixed with tests (D-044). Among them: a figure check the AI could game, a stop that depended on the AI remembering, an AI-chosen end date, a hand-over decided by matching words, a prepayment bigger than the savings, the route walked past the Planner's step.
- **New:** `run_custom_scenario` (26 tools), `MustHandOver` in the engine, typed `NeedsInformation` and `ToolHandOver` errors.

## Why

The five agents must look the same to anyone opening the repository, and the first two built after the Document Reader had skipped the grilling, the prototype and the independent review that it had.

## How to reproduce

```bash
pip install -e ".[dev,web,mcp]"
python3 -m pytest -q
python -m loanpilot.agents.scenario.scenario_eval
python -m loanpilot.agents.planner.planner_eval
```

## Result

All tests pass. Both accuracy sweeps clean (1,483 loans). Every enforcement rule was broken on purpose and a test failed each time (14 of 14).
