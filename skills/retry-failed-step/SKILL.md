---
name: retry-failed-step
description: Retry a step that failed for a temporary reason (such as an AI API timeout), a limited number of times, then hand over. Use around every AI call and external call.
---

# 46. Retry a failed step

| | |
|---|---|
| **Group** | I. Safety and reliability |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.agent.with_retry`. Tests in `tests/test_guards_and_reliability.py`. |

## When to use

- An AI call or other external call fails or times out.

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| step | function | The step |
| limit | integer | Maximum tries |

## Steps

1. Retry only temporary errors (timeout, rate limit, server error); never retry a validation or rule failure.
2. Wait longer before each try (for example 2, 4, 8 seconds).
3. Stop after the limit.
4. Log each try.
5. After the last failure, [hand-over-to-person](../hand-over-to-person/SKILL.md).

## Output

The step's result, or a hand-over after the last try.

## Stop and hand over if

- Limit reached.

## Open decision (proposed)

The retry limit is not decided yet. Proposed: 3 tries. The group agreed on 12 December 2026 to use the proposed value for now; it can be changed later.

## Related skills

- [hand-over-to-person](../hand-over-to-person/SKILL.md)
- [log-and-cap-cost](../log-and-cap-cost/SKILL.md)

## Example

The AI API times out twice and works on the third try; all three tries are logged.
