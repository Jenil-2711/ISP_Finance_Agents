---
name: replan-income-drop
description: Recheck affordability after income falls and work out the options, such as a longer tenure or a lower EMI. Use after an income_change event that lowers income.
---

# 24. Re-plan after income drops

| | |
|---|---|
| **Group** | D. Re-planning after an event |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.engine.replan_income_drop`. Tests in `tests/test_engine_replanning.py`. |

## When to use

- An `income_change` event lowers income; a scenario with lower income.

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| profile | borrower profile | With the new income |
| loans | list | Open loans |

## Steps

1. Rebuild the profile with the new income ([build-borrower-profile](../build-borrower-profile/SKILL.md)).
2. Run [check-affordability](../check-affordability/SKILL.md) on the current EMIs.
3. If affordable, report that nothing needs to change.
4. If not, for each loan work out the EMI with the tenure stretched to the maximum for its type; show the new EMI and the extra interest.
5. Show how much spare money each option leaves.

## Output

Affordability before and after, and the options with their EMI, months left and extra interest.

## Stop and hand over if

- No option makes the EMIs affordable: say so plainly and hand over to a person.

## Related skills

- [build-borrower-profile](../build-borrower-profile/SKILL.md)
- [check-affordability](../check-affordability/SKILL.md)
- [hand-over-to-person](../hand-over-to-person/SKILL.md)

## Example

Income falls by 20%: EMI share rises; the options show what stretching the home loan's tenure would do.
