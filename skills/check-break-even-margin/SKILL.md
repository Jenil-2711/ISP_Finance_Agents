---
name: check-break-even-margin
description: Check that the break-even month is comfortably before the end of the loan, so the switch is worth the effort and risk. Use after calculating break-even.
---

# 34. Check that break-even comes well before the loan ends

| | |
|---|---|
| **Group** | F. Refinancing and balance transfer |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.engine.break_even_margin`. Tests in `tests/test_engine_watching.py`. |

## When to use

- After [calculate-refinance-break-even](../calculate-refinance-break-even/SKILL.md).

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| break-even month | integer | Result |
| months left | integer | Loan |

## Steps

1. If break-even is "never", the switch fails.
2. Margin = months left − break-even month.
3. Compare the break-even month with the threshold (see the open decision).
4. Return pass or fail, with the margin.

## Output

`pass` or `fail`, the break-even month and the margin in months.

## Stop and hand over if

- Nothing beyond the general rules in the [skills README](../README.md#rules-for-every-skill).

## Open decision (proposed)

"Well before the end" needs a number. Proposed: break-even within the first half of the months left, and within 36 months. The group agreed on 12 December 2026 to use the proposed value for now; it can be changed later.

## Related skills

- [calculate-refinance-break-even](../calculate-refinance-break-even/SKILL.md)
- [recommend-refinance-decision](../recommend-refinance-decision/SKILL.md)

## Example

DC02: break-even never comes → fail.
