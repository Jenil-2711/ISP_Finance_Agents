---
name: calculate-next-reset-rate
description: Work out when a floating loan next resets and what its rate will be, using the benchmark in force on that date plus the spread. Use after a benchmark change.
---

# 16. Calculate the loan's rate at its next reset

| | |
|---|---|
| **Group** | C. Watching |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.engine.next_reset`. Tests in `tests/test_engine_watching.py`. |

## When to use

- After a benchmark change, or to show the person when their rate will next move.

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| terms | `RateTerms` | From [link-benchmark-rate](../link-benchmark-rate/SKILL.md) |
| date | date | Today or `as_of` |

## Steps

1. Reset dates fall every `reset_frequency_months` from the sanction date.
2. Find the last reset on or before the date, and the next one after it.
3. Rate at a reset = the benchmark in force on the reset date + the loan's spread.
4. Compare the next rate with the current rate.
5. Note the interest for each month uses the rate in force on the first day of that EMI period.

## Output

Current rate, next reset date, expected rate from that date, and the change.

## Stop and hand over if

- Fixed-rate loan: nothing to calculate.

## Related skills

- [link-benchmark-rate](../link-benchmark-rate/SKILL.md)
- [detect-benchmark-change](../detect-benchmark-change/SKILL.md)
- [replan-rate-change](../replan-rate-change/SKILL.md)

## Example

DC01 resets on the 10th every 3 months; after the 4 December 2026 hike its rate became 9.40% from 10 December 2026.
