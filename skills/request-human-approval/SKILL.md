---
name: request-human-approval
description: Show the recommendation, numbers and assumptions and let the person approve, choose another option or reject, with a reason. Use at the end of every flow; nothing is decided without this.
---

# 41. Ask the person to approve or override

| | |
|---|---|
| **Group** | H. Explaining and deciding |
| **Done by** | Person |
| **Engine code** | Planned (Day 11): an approval screen in the user interface. |

## When to use

- After a checked explanation; before anything is saved as the plan.

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| recommendation | text and data | Explanation and options |

## Steps

1. Show the recommendation, the options, the numbers and the assumptions.
2. Offer: Approve, Choose another option, Reject.
3. For Choose another or Reject, ask for a short reason.
4. Wait. Do nothing until the person answers.
5. Pass the answer to [record-decision](../record-decision/SKILL.md).

## Output

The person's decision, the option chosen and their reason.

## Stop and hand over if

- No answer: keep the current plan; do not act.

## Related skills

- [record-decision](../record-decision/SKILL.md)
- [save-plan-baseline](../save-plan-baseline/SKILL.md)
- [explain-result](../explain-result/SKILL.md)

## Example

DC04: the person sees prepay vs invest and chooses to invest half and prepay half; that becomes the plan.
