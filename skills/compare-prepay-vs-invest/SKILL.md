---
name: compare-prepay-vs-invest
description: Compare the interest saved by prepaying a loan with the value of investing the same money at a stated, assumed return. Use when a bonus or spare money arrives.
---

# 23. Compare prepaying with investing

| | |
|---|---|
| **Group** | D. Re-planning after an event |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.engine.prepay_vs_invest`. Tests in `tests/test_engine_replanning.py`. |

## When to use

- A `bonus` event; the person has spare savings and asks what to do.

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| amount | rupees | Bonus or savings |
| loan | loan state | The loan to prepay |
| assumed return | % a year | **Given by the person**, before or after tax |
| emergency buffer | rupees | Savings the person wants to keep |

## Steps

1. Check how much can be used: the buffer the person wants to keep comes out first (from their savings if given, otherwise from this amount). A negative buffer is refused.
2. Take the charge and lock-in from the rule-checked loan position (skill 37); refuse if the rules keep the loan in a lock-in.
3. **Prepay:** run [replan-part-prepayment](../replan-part-prepayment/SKILL.md) (reduce tenure); show interest saved and net interest saved (interest saved − charge).
4. **Invest:** grow the same amount at the assumed return, compounded monthly, to the same end date.
5. Put both on the same footing: value at the end of the loan as it now stands, without the prepayment (D-024). Once the prepaid loan ends, the prepay path invests each freed-up EMI at the same assumed return.
6. Show the assumed return and whether it is before or after tax, every time.
7. Never call one option "right"; this is a comparison under stated assumptions.

## Output

Prepay result, invest result, the difference, and the assumptions used.

## Stop and hand over if

- No assumed return given: ask the person; do not pick one.

## Related skills

- [replan-part-prepayment](../replan-part-prepayment/SKILL.md)
- [detect-life-events](../detect-life-events/SKILL.md)
- [explain-result](../explain-result/SKILL.md)

## Example

DC04 (B0004): bonus ₹3,00,000, savings ₹4,50,000, home loan at 7.75%. Shown side by side with the person's chosen return.
