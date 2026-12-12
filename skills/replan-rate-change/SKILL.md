---
name: replan-rate-change
description: Work out the options after a floating rate changes: raise the EMI, lengthen the tenure, a mix of both, or switch to a fixed rate. Use after every reset that changes the rate.
---

# 21. Re-plan after a rate change

| | |
|---|---|
| **Group** | D. Re-planning after an event |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.engine.replan_rate_change` (uses `emi_to_finish_in`). Tests in `tests/test_engine_replanning.py`. |

## When to use

- A loan's rate changes at a reset (from [calculate-next-reset-rate](../calculate-next-reset-rate/SKILL.md)).

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| loan state | balance, EMI, months left | [report-loan-status](../report-loan-status/SKILL.md) |
| new rate | % a year | Next reset rate |
| fixed offer | optional | Same lender's fixed rate in `rate_table.csv` |

## Steps

1. Refuse a planned end date past the maximum tenure for the loan type (D-017).
2. **Option 1, keep the EMI:** new months left with [solve-tenure-or-amount](../solve-tenure-or-amount/SKILL.md); apply [enforce-minimum-emi](../enforce-minimum-emi/SKILL.md).
3. **Option 2, keep the end date:** the smallest EMI that still finishes on the planned end date on its own, without the minimum-EMI rule having to raise it later. A plain EMI formula is not enough when another reset is coming (up or down), so the engine searches for it on the rate path.
4. **Option 3, a mix:** a stated EMI between the two (for example halfway), and its months left.
5. **Option 4, switch to fixed:** the same lender's fixed rate for this loan type; its EMI and total cost, plus any switching fee.
6. For each option, total interest over the rest of the loan with [calculate-total-cost](../calculate-total-cost/SKILL.md), and, given the borrower's profile, whether it is affordable. Name option 2 "raise" or "lower" the EMI as it really does.
7. These are the choices RBI's 2023 reset rules say a lender must offer (R3, verified). A switch to fixed is offered at the lender's option since 1 October 2025, so show option 4 only when the lender offers a fixed rate.

## Output

A table of options: EMI, months left, end date, total interest, and the difference from today's plan.

## Stop and hand over if

- The new EMI in option 2 fails affordability: still show it, flagged.

## Related skills

- [calculate-next-reset-rate](../calculate-next-reset-rate/SKILL.md)
- [solve-tenure-or-amount](../solve-tenure-or-amount/SKILL.md)
- [enforce-minimum-emi](../enforce-minimum-emi/SKILL.md)
- [compare-scenarios](../compare-scenarios/SKILL.md)

## Example

DC05: the EMI stayed at ₹31,361.24 and the tenure grew to 223 months. Option 2 shows the EMI needed to finish in the original 180 months.
