---
name: calculate-emi
description: Calculate the monthly instalment for a loan amount, annual rate and tenure. Use whenever an EMI is needed; never let the AI do this arithmetic.
---

# 08. Calculate the EMI

| | |
|---|---|
| **Group** | B. Planning |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.loan_math.emi(principal, annual_pct, months)` (tests in `tests/test_loan_math.py` and `tests/test_engine_planning.py`). |

## When to use

- Any time an EMI is needed: a new plan, a re-plan, an offer, a scenario.

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| principal | rupees (Decimal) | Loan amount or outstanding balance |
| annual_pct | % a year (Decimal) | Interest rate |
| months | integer | Tenure in months |

## Steps

1. Check months > 0 and principal ≥ 0.
2. Work out the monthly rate `r = annual_pct / 1200`.
3. If r = 0, EMI = principal / months.
4. Otherwise EMI = P × r × (1 + r)^n / ((1 + r)^n − 1).
5. Round the EMI **up** to the paisa so the loan is always repaid within the tenure.

## Output

The EMI in rupees, to the paisa.

## Stop and hand over if

- months ≤ 0 or a negative amount: invalid input.

## Related skills

- [build-amortisation-schedule](../build-amortisation-schedule/SKILL.md)
- [calculate-total-cost](../calculate-total-cost/SKILL.md)
- [solve-tenure-or-amount](../solve-tenure-or-amount/SKILL.md)

## Example

₹55,00,000 at 7.40% for 300 months gives an EMI of ₹40,287.44 (DC01 at sanction). ₹35,00,000 at 6.95% for 180 months gives ₹31,361.24 (DC05).
