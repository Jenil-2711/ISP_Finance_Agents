---
name: replan-part-prepayment
description: Show the effect of a part-prepayment both ways: keep the EMI and shorten the tenure, or keep the tenure and lower the EMI. Use when the person prepays or plans to.
---

# 22. Re-plan after a part-prepayment

| | |
|---|---|
| **Group** | D. Re-planning after an event |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.engine.replan_part_prepayment`. Tests in `tests/test_engine_replanning.py`. |

## When to use

- A `part_prepayment` event, or the person asks "what if I prepay ₹X?"

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| loan state | balance, EMI, months left | Loan status |
| amount | rupees | Prepayment |
| charge | % or rupees | From [check-prepayment-charge-rules](../check-prepayment-charge-rules/SKILL.md) |

## Steps

1. Check the prepaid amount (the amount less the charge) is less than the balance (closing the loan is a foreclosure, handled separately).
2. Take the charge and lock-in from the rule-checked loan position (skill 37), never from the raw contract. If the rules keep the loan in a lock-in, refuse.
3. The amount is all the money the person spends, charge included (D-054): the charge and its GST are taken out of it, and what is left (the prepaid amount) reaches the loan. New balance = balance − prepaid amount.
4. **Reduce tenure:** keep the EMI; new months left; interest saved.
5. **Reduce EMI:** keep months left; new EMI; interest saved.
6. Net saving for each = interest saved − prepayment charge.

## Output

Both options side by side: new EMI, new months left, interest saved, charge, net saving.

## Stop and hand over if

- The rules keep the loan in its lock-in: report the date it ends and stop.

## Related skills

- [check-prepayment-charge-rules](../check-prepayment-charge-rules/SKILL.md)
- [compare-prepay-vs-invest](../compare-prepay-vs-invest/SKILL.md)
- [build-amortisation-schedule](../build-amortisation-schedule/SKILL.md)

## Example

DC03: a fixed personal loan with a 3.5% part-prepayment charge; the charge is shown and taken off the saving.
