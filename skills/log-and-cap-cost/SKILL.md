---
name: log-and-cap-cost
description: Log each skill run and AI call (with Langfuse) and stop when spending reaches the cap. Use on every run.
---

# 48. Log every step and cap the cost

| | |
|---|---|
| **Group** | I. Safety and reliability |
| **Done by** | Code |
| **Engine code** | Code part built and tested: `loanpilot.agent.RunLog` (masked JSON-lines log) and `loanpilot.agent.Budget`. Langfuse tracing is added with the AI model. Tests in `tests/test_guards_and_reliability.py`. |

## When to use

- Every skill run and every AI call.

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| event | data | Skill name, inputs summary, result, time, tokens, cost |

## Steps

1. Mask every key and value before writing ([mask-personal-data](../mask-personal-data/SKILL.md)), with the borrower's known names and addresses, which the log must be given. The line stays valid and readable.
2. Log the skill, its result status, how long it took, and for AI calls the model, tokens and cost.
3. Add the cost to the running total for the run and the day.
4. If the total reaches the cap, stop and hand over.

## Output

A log entry, and the running cost.

## Stop and hand over if

- Cost cap reached.

## Open decision (proposed)

The cost cap per run and per day is not decided yet; it depends on which AI model is chosen (still an open decision). The group agreed on 12 December 2026 to use the proposed value for now; it can be changed later.

## Related skills

- [mask-personal-data](../mask-personal-data/SKILL.md)
- [hand-over-to-person](../hand-over-to-person/SKILL.md)
- [retry-failed-step](../retry-failed-step/SKILL.md)

## Example

A refinance check for DC01: 6 skills, 2 AI calls, cost logged and well under the cap.
