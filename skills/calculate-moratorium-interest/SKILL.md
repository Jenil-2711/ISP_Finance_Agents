---
name: calculate-moratorium-interest
description: Add up the simple interest that builds during an education loan's moratorium and add it to the loan when repayment starts. Use for any loan with moratorium_months above zero.
---

# 27. Calculate moratorium interest

| | |
|---|---|
| **Group** | D. Re-planning after an event |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.engine.moratorium_interest`. Tests in `tests/test_engine_replanning.py`. |

## When to use

- An education loan with `moratorium_months` > 0, at the start of its schedule.

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| contract | `LoanContract` | The loan |
| rates | `RateSource` | Benchmarks |

## Steps

1. For each moratorium month, find the rate in force at the start of that month.
2. Interest for the month = sanctioned amount × rate / 1200, rounded to the paisa (simple interest: no interest on interest).
3. Add all months together.
4. Opening balance for repayment = sanctioned amount + moratorium interest.

## Output

Moratorium interest and the opening balance for repayment.

## Stop and hand over if

- Moratorium set on a non-education loan: invalid; send back to the checks.

## Related skills

- [build-amortisation-schedule](../build-amortisation-schedule/SKILL.md)
- [calculate-emi](../calculate-emi/SKILL.md)

## Example

An education loan of ₹10,00,000 at 10% with a 24-month moratorium builds ₹2,00,000 of interest (₹10,00,000 × 10% × 2 years) if the rate stays at 10%, so repayment starts on ₹12,00,000.
