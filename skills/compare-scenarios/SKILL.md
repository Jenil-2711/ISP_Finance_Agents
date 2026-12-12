---
name: compare-scenarios
description: Put the base case and every scenario in one table with the differences, so the person can compare. Use after running scenarios.
---

# 31. Show scenarios side by side

| | |
|---|---|
| **Group** | E. What-if scenarios |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.engine.compare_scenarios`. Tests in `tests/test_engine_replanning.py`. |

## When to use

- After [run-scenarios](../run-scenarios/SKILL.md).

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| results | list | Base case and scenarios |

## Steps

1. One row per scenario: EMI, months left, end date, total interest.
2. Add the difference from the base case for each number.
3. Order by impact on total interest, largest first.
4. Mark any scenario that is stretched or not affordable.

## Output

A comparison table, ready for [explain-result](../explain-result/SKILL.md).

## Stop and hand over if

- Nothing beyond the general rules in the [skills README](../README.md#rules-for-every-skill).

## Related skills

- [run-scenarios](../run-scenarios/SKILL.md)
- [explain-result](../explain-result/SKILL.md)

## Example

DC05: one table with rows for the base case, repo +0.50, repo −0.50 and EMI +10%, and columns for EMI, months left, end date, total interest and the change from the base case.
