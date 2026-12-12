---
name: check-affordability
description: Check whether a borrower can afford an EMI from their income, expenses and other EMIs. Use before recommending any plan or after an income change.
---

# 12. Check affordability

| | |
|---|---|
| **Group** | B. Planning |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.engine.affordability`. |

## When to use

- Before recommending a plan; after an income change; in scenarios with lower income.

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| profile | borrower profile | From [build-borrower-profile](../build-borrower-profile/SKILL.md) |
| new EMI | rupees | The EMI being tested |

## Steps

1. Total EMI = existing EMIs (minus the one being replaced, if any) + new EMI.
2. EMI share = total EMI / monthly net income.
3. Spare money = income − expenses − total EMI.
4. Compare the EMI share with the warning level and flag if spare money is below zero.
5. Return the figures; never refuse on the borrower's behalf: the person decides.

## Output

EMI share of income, spare money each month, and a flag: `ok`, `stretched` or `not affordable`.

## Stop and hand over if

- Income missing or zero.

## Open decision (proposed)

The warning levels for `stretched` and `not affordable` are not decided yet. Proposed: stretched above 50% of income, not affordable when spare money is below zero. The group agreed on 12 December 2026 to use the proposed value for now; it can be changed later.

## Related skills

- [build-borrower-profile](../build-borrower-profile/SKILL.md)
- [replan-income-drop](../replan-income-drop/SKILL.md)
- [recommend-loan-plan](../recommend-loan-plan/SKILL.md)

## Example

The group chose not to cap EMI burden in the data (decision D-021): 9 borrowers pay over 60% of income in EMIs, and this skill should flag them.
