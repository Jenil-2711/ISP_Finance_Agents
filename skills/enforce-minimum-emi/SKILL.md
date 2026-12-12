---
name: enforce-minimum-emi
description: When a rate rise makes the EMI too small to repay the loan within the maximum tenure for its type, raise it to the smallest EMI that does. Use after every rate change.
---

# 26. Raise the EMI to the minimum needed

| | |
|---|---|
| **Group** | D. Re-planning after an event |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.engine.minimum_emi` (the same rule runs inside the schedule and the simulation). Tests in `tests/test_engine_replanning.py`. |

## When to use

- After every rate change on a floating loan (decision D-017).

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| balance | rupees | Outstanding |
| new rate | % a year | Rate |
| EMIs paid | integer | So far |
| loan type | text | For the maximum tenure |

## Steps

1. Months allowed = maximum tenure for the type (home 360, car 84, education 180, personal 60, business 120) − EMIs paid.
2. Needed EMI = [calculate-emi](../calculate-emi/SKILL.md)(balance, new rate, months allowed).
3. If the current EMI is below the needed EMI, raise it to the needed EMI.
4. Record that the EMI was raised, and by how much.

## Output

The EMI to use, and whether it was raised.

## Stop and hand over if

- Months allowed is zero or less: the loan has passed its maximum; hand over.

## Related skills

- [replan-rate-change](../replan-rate-change/SKILL.md)
- [build-amortisation-schedule](../build-amortisation-schedule/SKILL.md)

## Example

DC01: after the 2022–23 hikes the EMI was raised from ₹40,287.44 to ₹47,245.46, otherwise the loan would have run past 360 months.
