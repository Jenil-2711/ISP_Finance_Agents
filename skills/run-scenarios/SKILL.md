---
name: run-scenarios
description: Run each scenario through the engine and collect the results. Use after a scenario set has been built.
---

# 30. Run every scenario

| | |
|---|---|
| **Group** | E. What-if scenarios |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.engine.run_scenarios`. Tests in `tests/test_engine_replanning.py`. |

## When to use

- After [build-scenario-set](../build-scenario-set/SKILL.md).

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| scenarios | list | Scenario data |
| loan | loan state | Current loan |

## Steps

1. Run the base case first (nothing changes).
2. For each scenario, change only the stated input from the stated date and rebuild the schedule.
3. Apply the same rules as the real loan (EMI kept on rate change, minimum EMI rule).
4. Collect EMI, months left, end date and total interest.
5. If one scenario fails (for example an EMI below the interest), record the error and carry on with the others.

## Output

Results for the base case and every scenario.

## Stop and hand over if

- The base case fails: stop; the loan data is wrong.

## Related skills

- [build-scenario-set](../build-scenario-set/SKILL.md)
- [compare-scenarios](../compare-scenarios/SKILL.md)
- [build-amortisation-schedule](../build-amortisation-schedule/SKILL.md)

## Example

Repo +0.50 on DC05: months left and total interest rise; numbers from the engine.
