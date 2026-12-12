---
name: recommend-refinance-decision
description: Read the refinance results and recommend switching, staying, or asking the current lender to match. Use after the break-even checks.
---

# 36. Recommend switching, staying or negotiating

| | |
|---|---|
| **Group** | F. Refinancing and balance transfer |
| **Done by** | AI |
| **Engine code** | Planned (Day 8): the Refinance Monitor agent. |

## When to use

- After [check-break-even-margin](../check-break-even-margin/SKILL.md) and, for MCLR loans, [check-same-lender-repricing](../check-same-lender-repricing/SKILL.md).

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| results | list | Each option's saving, cost, break-even and margin |

## Steps

1. If no option passes, recommend staying and say why (with the numbers).
2. If a same-lender option saves nearly as much as a transfer, recommend it: less hassle, no transfer fees.
3. If a transfer clearly wins, recommend it, and suggest asking the current lender to match first.
4. Note the risks: floating rates move; teaser offers; the assumption that the benchmark stays where it is.
5. Hand to [explain-result](../explain-result/SKILL.md) and [request-human-approval](../request-human-approval/SKILL.md).

## Output

Stay, switch or negotiate, with reasons and numbers.

## Stop and hand over if

- Results are incomplete (a rule check is uncertain): present both outcomes, do not recommend.

## Related skills

- [calculate-refinance-break-even](../calculate-refinance-break-even/SKILL.md)
- [check-same-lender-repricing](../check-same-lender-repricing/SKILL.md)
- [explain-result](../explain-result/SKILL.md)

## Example

DC01: switch (or negotiate). DC02: stay; the saving never covers the cost.
