---
name: validate-loan-details
description: Check that a loan record is complete and its values are in sensible ranges and consistent with each other. Use after a document is read or a loan is typed in.
---

# 03. Check the loan details

| | |
|---|---|
| **Group** | A. Taking in a loan |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.validation.validate_loan`. All 1,483 dataset loans pass it. Tests in `tests/test_engine_watching.py`. |

## When to use

- After [read-loan-document](../read-loan-document/SKILL.md), or when the person types a loan in.

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| loan | loan record | Draft from the document, or the person's form |

## Steps

1. Check the required fields are present: loan type, purpose, sanction date, first EMI date, sanctioned amount, tenure, rate type, and either (benchmark, spread, reset frequency) for floating or fixed rate for fixed.
2. Check allowed values: loan type is home, car, education, personal or business; purpose is personal or business; rate type is fixed or floating; benchmark is repo, mclr or lender_reference_rate.
3. Check ranges: amount above zero; tenure from 1 month up to the maximum for the type (home 360, car 84, education 180, personal 60, business 120); rates and charges between 0% and 36% a year.
4. Check dates: the first EMI date is after the sanction date; the sanction date is not in the future; loans before 1 April 2016 are out of scope; both dates fall on days 1 to 28 (LoanPilot v1 steps dates month by month and supports only these days).
5. Check the lock-in is a whole number of months, 0 or more, and no longer than the loan.
6. Check consistency: a business loan has purpose business, and only a business loan does; a floating loan has no fixed rate; a fixed loan has no benchmark; a moratorium is only on education loans; reset frequency matches the benchmark (repo 3, mclr 6 or 12, lender reference 3).
7. Return every problem found, not just the first.

## Output

`valid: true`, or a list of problems, each with the field, the value and the reason.

## Stop and hand over if

- Any required field is missing or out of range: send the list to [confirm-loan-details](../confirm-loan-details/SKILL.md) for the person to fix.

## Related skills

- [read-loan-document](../read-loan-document/SKILL.md)
- [confirm-loan-details](../confirm-loan-details/SKILL.md)
- [classify-loan-for-rules](../classify-loan-for-rules/SKILL.md)

## Example

A car loan with a tenure of 120 months fails: the maximum for a car loan is 84 months.
