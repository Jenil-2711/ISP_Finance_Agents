# 011. The Scenario agent

**Date and day:** 18 December 2026, Day 8
**Pull request:** none yet

## What changed

- Built agent 3, the Scenario agent: `src/loanpilot/agents/scenario/` (agent and accuracy sweep), `tests/agents/scenario/` (31 tests), and `Agents/scenario/` (spec, five tickets, accuracy report, look-back).
- The options table is built by code from the engine's tool results (D-042). The tools are limited to the role card and checked against the request: the borrower's own loans only; amounts, income and a fixed rate only as the person gave them.
- Stops enforced in code: a missing person-given value (`needs_information`), a failed base case, an EMI too low to repay, the cost cap, or nothing priced (hand-over with a checkpoint). A failing scenario is recorded and the rest carry on.
- Enabling change: `tools.py` raises a typed `NeedsInformation` for a missing person-given value, and the runtime's tool-error event carries it.
- Fixed a pre-existing failing test: the repository map now lists the numbered infographic.

## Why

Plan item 4.2. The role card said every figure must equal the engine's and a missing return must stop and ask; doing both in code means neither depends on the model.

## How to reproduce

```bash
pip install -e ".[dev,web,mcp]"
python3 -m pytest -q
python -m loanpilot.agents.scenario.scenario_eval
```

## Result

All tests pass. On all 1,483 loans, 11,188 options: none lost or changed (scripted stand-in for the AI; the live AI is not measured yet).
