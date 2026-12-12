---
name: build-amortisation-schedule
description: List every month of a loan with interest, principal, payment and balance, following rate resets and prepayments. Use for plans, re-plans and totals.
---

# 09. Build the month-by-month schedule

| | |
|---|---|
| **Group** | B. Planning |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.engine.schedule` (full schedule), `loanpilot.engine.constant_rate_schedule` (one rate), and `loanpilot.engine.PlanningRates` (future rates held at `as_of`, plus scenario shifts). |

## When to use

- Whenever totals, balances on a date, or a full schedule are needed.

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| loan | `LoanContract` | Confirmed loan |
| rates | `RateSource` | Benchmark histories |
| prepayments | list | Planned or past part-prepayments |
| rate path | optional | Future rates for a scenario |

## Steps

1. Start from the opening balance (sanctioned amount plus any moratorium interest).
2. For each month: find the rate in force at the start of the period; interest = balance × rate / 1200, rounded to the paisa (halves up).
3. Payment = the EMI (or less in the final month); principal = payment − interest; new balance = balance − principal.
4. If the rate changed, keep the EMI and let the tenure move; apply [enforce-minimum-emi](../enforce-minimum-emi/SKILL.md).
5. Apply any part-prepayment right after the last EMI due on or before its date.
6. Clear a leftover balance below ₹1 with the payment that leaves it; stop when the balance reaches zero.
7. Return each row: month number, due date (the 5th), rate, opening balance, interest, principal, payment, closing balance.

## Output

A table with one row per month, plus totals (interest, payments, months).

## Stop and hand over if

- The EMI does not cover the monthly interest: the loan never ends.
- The EMI would take the loan past the maximum tenure for its type (D-017).

## Related skills

- [calculate-emi](../calculate-emi/SKILL.md)
- [calculate-total-cost](../calculate-total-cost/SKILL.md)
- [enforce-minimum-emi](../enforce-minimum-emi/SKILL.md)
- [calculate-moratorium-interest](../calculate-moratorium-interest/SKILL.md)

## Example

DC01 (LN00001) from March 2021 to `as_of` ends with a balance of ₹51,07,583.98, the value in the demo cases.
