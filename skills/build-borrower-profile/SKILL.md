---
name: build-borrower-profile
description: Put together a borrower's income, expenses, savings, credit score band and all their loans and EMIs, with EMI as a share of income. Use before any plan or affordability check.
---

# 07. Build the borrower's picture

| | |
|---|---|
| **Group** | A. Taking in a loan |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.profile.build_profile` (tests in `tests/test_engine_planning.py`). |

## When to use

- Before planning, re-planning or checking affordability for a borrower.

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| borrower_id | text | `borrowers.csv` |
| loans | list | All the borrower's loans in `loans.csv` |
| events | list | Income changes in `life_events.csv` |

## Steps

1. Read the borrower's monthly net income, monthly expenses, liquid savings, credit score and employment type.
2. Apply the latest `income_change` event on or before the date being checked.
3. Work out the credit score band with `credit_score_band`.
4. List every open loan with its current EMI and balance.
5. Add up total EMIs; work out EMI as a share of income, and money left each month (income − expenses − EMIs).

## Output

A borrower profile: income, expenses, savings, score and band, loans, total EMI, EMI share of income, and spare money each month.

## Stop and hand over if

- Income is zero or missing: affordability cannot be judged; ask the person.

## Related skills

- [check-affordability](../check-affordability/SKILL.md)
- [replan-income-drop](../replan-income-drop/SKILL.md)
- [replan-income-rise](../replan-income-rise/SKILL.md)

## Example

DC07 (B0007): income ₹2,60,000, expenses ₹90,000, three loans (home, car, personal).
