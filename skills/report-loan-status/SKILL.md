---
name: report-loan-status
description: Show a loan's balance, current rate, EMI, interest paid so far and months left on a date. Use for monthly updates and whenever the person asks where their loan stands.
---

# 20. Give a loan status update

| | |
|---|---|
| **Group** | C. Watching |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.engine.loan_status`. Tests in `tests/test_engine_watching.py`. |

## When to use

- Monthly update; the person asks about a loan.

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| loan | `LoanContract` | Confirmed loan |
| prepayments | list | Past prepayments |
| date | date | Usually `as_of` |

## Steps

1. Run the simulation up to the date.
2. Read the EMI, balance, EMIs paid and months left.
3. Add up interest paid so far from the schedule.
4. Show months left two ways: at the rate for the next EMI period (as stored in `loans.csv`), and projected with resets still to come (benchmarks held at `as_of`). Compare the projected total with the original tenure.

## Output

Balance, rate now, EMI, EMIs paid, months left, interest paid so far, and the change from the original tenure.

## Stop and hand over if

- Simulation error (for example the EMI does not cover interest): report it and hand over.

## Related skills

- [build-amortisation-schedule](../build-amortisation-schedule/SKILL.md)
- [replan-rate-change](../replan-rate-change/SKILL.md)

## Example

DC05 on `as_of`: rate 8.45%, EMI ₹31,361.24, 61 EMIs paid, 162 left at the current rate. Its next reset (18 February 2027) brings the December hike (8.95%), so 171 months are really left: 232 in total instead of 180.
