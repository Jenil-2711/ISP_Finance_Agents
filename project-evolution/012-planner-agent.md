# 012. The Planner agent

**Date and day:** 18 December 2026, Day 8
**Pull request:** none yet

## What changed

- Built agent 4, the Planner: `src/loanpilot/agents/planner/` (ranking, agent, accuracy sweep), `tests/agents/planner/` (54 tests), and `Agents/planner/` (spec, five tickets, accuracy report, look-back).
- Code ranks each decision's options under the person's goal and accepts only the engine's first choice among the options the engine does not flag (D-043). The AI names an option by id, writes number-checked reasons and chooses the next step.
- Stops in code: no affordable option, a missing amount, an unrecommended decision, the cost cap, or nothing to recommend (hand-over with a checkpoint).
- New run tool `record_recommendation` on the Planner's role card; `role_cards.py` lists it with the other run tools.
- Shared pieces (guards, number check, event tap) moved from the Scenario agent to `src/loanpilot/agents/common.py`; the Scenario tests are unchanged.

## Why

Plan item 4.3. The plan says the recommendation must match the engine's own ranking; enforcing it in code makes that provable on every loan.

## How to reproduce

```bash
pip install -e ".[dev,web,mcp]"
python3 -m pytest -q
python -m loanpilot.agents.planner.planner_eval
```

## Result

All tests pass. On all 1,483 loans only the engine's first choice can be recommended (2,688 decisions, 8,042 options tried, 62 decisions with every option flagged hand over). Scripted stand-in for the AI; DC01, DC02 and DC06 wait for the Refinance Monitor.
