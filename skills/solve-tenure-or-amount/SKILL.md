---
name: solve-tenure-or-amount
description: Find how many months a chosen EMI takes to repay a loan, or the largest loan a chosen EMI can carry. Use when the person starts from a monthly budget.
---

# 11. Work out the tenure or the loan amount for a chosen EMI

| | |
|---|---|
| **Group** | B. Planning |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.engine.tenure_for_emi` and `loanpilot.engine.max_principal`. |

## When to use

- The person says "I can pay ₹X a month"; or a re-plan keeps the EMI and needs the new tenure.

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| EMI | rupees | The person's budget |
| rate | % a year | Rate |
| principal or tenure | rupees or months | Whichever is known |

## Steps

1. **Tenure:** check EMI > first month's interest, otherwise the loan never ends.
2. Count months by running the schedule until the balance is zero (`months_to_repay`). The formula n = −log(1 − P × r / EMI) / log(1 + r) gives a check value.
3. **Amount:** P = EMI × ((1 + r)^n − 1) / (r × (1 + r)^n), rounded **down** to the rupee.
4. Check the result with [calculate-emi](../calculate-emi/SKILL.md): the EMI for that amount must not exceed the budget.
5. Check the tenure is within the maximum for the loan type.

## Output

Months needed, or the largest loan amount, plus the check values.

## Stop and hand over if

- The EMI does not cover the first month's interest.
- The tenure needed is above the maximum for the type.

## Related skills

- [calculate-emi](../calculate-emi/SKILL.md)
- [check-affordability](../check-affordability/SKILL.md)
- [replan-rate-change](../replan-rate-change/SKILL.md)

## Example

DC05: the EMI stayed at ₹31,361.24 after the rate rose to 8.45%, so the loan now needs 162 more months; it runs 223 months instead of 180.
