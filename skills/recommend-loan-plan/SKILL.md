---
name: recommend-loan-plan
description: Choose the best plan from the engine's results and explain why, with numbers. Use at the end of planning, before asking the person to approve.
---

# 14. Recommend a loan plan

| | |
|---|---|
| **Group** | B. Planning |
| **Done by** | AI |
| **Engine code** | Planned (Day 8): the Planner agent. |

## When to use

- After offers or plans have been calculated and compared.

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| options | list | From [compare-loan-offers](../compare-loan-offers/SKILL.md) or a re-plan |
| affordability | result | From [check-affordability](../check-affordability/SKILL.md) |
| person's goal | text | Lowest total cost, lowest EMI, or finish sooner |

## Steps

1. Read every option and its numbers; do not calculate anything new.
2. Drop options that fail affordability, or explain the risk if the person still wants them.
3. Pick the option that best fits the person's stated goal. If no goal is stated, choose lowest total cost and say so.
4. List the trade-offs: what the person gives up with this choice.
5. Hand the choice to [explain-result](../explain-result/SKILL.md), then [request-human-approval](../request-human-approval/SKILL.md).

## Output

A recommended option, the reason, the trade-offs, and the alternatives.

## Stop and hand over if

- Two options are within ₹1,000 of each other on total cost: present both as equal and let the person choose.

## Related skills

- [compare-loan-offers](../compare-loan-offers/SKILL.md)
- [explain-result](../explain-result/SKILL.md)
- [request-human-approval](../request-human-approval/SKILL.md)

## Example

DC06: recommend the 8.45% offer, not the 8.35% teaser, because it costs less over the loan.
