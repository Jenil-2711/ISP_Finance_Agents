---
name: choose-calculations-for-event
description: Read an event and pick which skills to run, in what order. Use whenever a new event or question arrives; the AI chooses, the code calculates.
---

# 28. Decide which calculations an event needs

| | |
|---|---|
| **Group** | D. Re-planning after an event |
| **Done by** | AI |
| **Engine code** | Planned (Day 8): the Planner agent's routing step. |

## When to use

- A new rate change, life event, offer or question from the person.

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| event | event | From [detect-benchmark-change](../detect-benchmark-change/SKILL.md), [detect-life-events](../detect-life-events/SKILL.md) or the person |

## Steps

1. Identify the event type.
2. Pick skills from this table: rate change → replan-rate-change; part-prepayment → replan-part-prepayment; bonus → compare-prepay-vs-invest; income down → replan-income-drop; income up → replan-income-rise; better offer → calculate-refinance-break-even; question → the skill that answers it.
3. Add [check-prepayment-charge-rules](../check-prepayment-charge-rules/SKILL.md) whenever money would leave the loan early.
4. Add [build-scenario-set](../build-scenario-set/SKILL.md) if the person asks "what if".
5. Write the plan as an ordered list of skill names with their inputs; the code runs them.

## Output

An ordered list of skills to run, with inputs.

## Stop and hand over if

- The event fits no skill: hand over to a person rather than invent a calculation.

## Related skills

- [detect-life-events](../detect-life-events/SKILL.md)
- [detect-benchmark-change](../detect-benchmark-change/SKILL.md)
- [hand-over-to-person](../hand-over-to-person/SKILL.md)

## Example

Event: bonus ₹3,00,000 (DC04) → plan: check-prepayment-charge-rules, compare-prepay-vs-invest, explain-result, request-human-approval.
