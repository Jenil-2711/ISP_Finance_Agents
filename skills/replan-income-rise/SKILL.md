---
name: replan-income-rise
description: Show what raising the EMI would save after income goes up. Use after an income_change event that raises income.
---

# 25. Re-plan after income rises

| | |
|---|---|
| **Group** | D. Re-planning after an event |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.engine.replan_income_rise`. Tests in `tests/test_engine_replanning.py`. |

## When to use

- An `income_change` event raises income.

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| profile | borrower profile | With the new income |
| loan | loan state | The loan |
| extra EMI | rupees | Optional; otherwise try steps |

## Steps

1. Work out the new spare money each month.
2. Try EMI increases (for example +5%, +10%, +20%, or the amount the person chooses). Only rises: a cut is refused here.
3. For each, new months left and interest saved.
4. Check each stays affordable, given the borrower's profile with the new income.

## Output

A table: higher EMI, months left, months saved, interest saved.

## Stop and hand over if

- Income rise is temporary (for example a one-off): treat it as a bonus instead.

## Related skills

- [solve-tenure-or-amount](../solve-tenure-or-amount/SKILL.md)
- [check-affordability](../check-affordability/SKILL.md)
- [compare-prepay-vs-invest](../compare-prepay-vs-invest/SKILL.md)

## Example

Income rises by ₹20,000 a month: raising the EMI by 10% shortens the loan by N months (N from the engine).
