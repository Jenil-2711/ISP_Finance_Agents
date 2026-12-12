---
name: calculate-refinance-break-even
description: Compare the old and new EMI over the same remaining tenure and find the first month when total savings cover the switching cost. Use for every refinance check.
---

# 33. Calculate the monthly saving and break-even month

| | |
|---|---|
| **Group** | F. Refinancing and balance transfer |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.engine.break_even`. Tests in `tests/test_engine_watching.py`. |

## When to use

- After [calculate-switching-cost](../calculate-switching-cost/SKILL.md).

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| old loan | loan state | Balance, rate, months left |
| offer rate | % a year | New rate |
| switching cost | rupees | Total |

## Steps

1. New EMI = [calculate-emi](../calculate-emi/SKILL.md)(balance, new rate, the same months left).
2. Monthly saving = old EMI − new EMI.
3. Add up savings month by month; break-even month = the first month the total reaches the switching cost.
4. Total net saving = all monthly savings − switching cost.
5. For floating loans, assume the benchmark stays where it is and say so (scenarios cover changes).

## Output

New EMI, monthly saving, break-even month (or "never"), and total net saving.

## Stop and hand over if

- The new EMI is not lower: break-even is "never".

## Related skills

- [calculate-switching-cost](../calculate-switching-cost/SKILL.md)
- [check-break-even-margin](../check-break-even-margin/SKILL.md)
- [recommend-refinance-decision](../recommend-refinance-decision/SKILL.md)

## Example

DC01 (9.40% → 8.45%, 211 months left): the break-even comes early. DC02 (11 months left, ≥ ₹12,000 cost): never.
