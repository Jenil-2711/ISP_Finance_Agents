---
name: save-plan-baseline
description: Store the approved plan (EMI, tenure, schedule summary) so later checks compare against it. Use after the person approves a plan.
---

# 43. Save the approved plan as the new baseline

| | |
|---|---|
| **Group** | H. Explaining and deciding |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.store.Store.save_baseline` and `current_baseline`. Tests in `tests/test_guards_and_reliability.py`. |

## When to use

- The person approves a plan.

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| plan | data | The approved option |
| decision ID | text | From [record-decision](../record-decision/SKILL.md) |

## Steps

1. Save the plan: EMI, months left, end date, total interest, assumptions, decision ID.
2. Keep the previous baseline; mark it replaced.
3. Future status updates and alerts compare against this baseline.

## Output

The new baseline, linked to its decision.

## Stop and hand over if

- Nothing beyond the general rules in the [skills README](../README.md#rules-for-every-skill).

## Related skills

- [record-decision](../record-decision/SKILL.md)
- [report-loan-status](../report-loan-status/SKILL.md)

## Example

After DC05's person chooses to raise the EMI, the new EMI and end date become the baseline.
