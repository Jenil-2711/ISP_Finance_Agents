---
name: hand-over-to-person
description: Stop the run and pass the case to a person, with the reason and everything done so far, when data is missing, a check fails, the case is out of scope or the AI is unsure. Use whenever any skill says stop.
---

# 45. Stop and hand over to a person

| | |
|---|---|
| **Group** | I. Safety and reliability |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.agent.hand_over` and `HandOverNeeded`. Tests in `tests/test_guards_and_reliability.py`. |

## When to use

- Any skill's "Stop and hand over if" condition is met.

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| reason | text | Why |
| state | data | Everything done so far |

## Steps

1. Stop running further skills.
2. Save a checkpoint ([save-checkpoint](../save-checkpoint/SKILL.md)), with every key and value masked first, using the borrower's known names and addresses, so the hand-over itself can never fail on personal data.
3. Write a short note: what was asked, what was done, what failed and what is needed.
4. Show it to the person; never guess to carry on.
5. Log the hand-over.

## Output

A hand-over note and a saved checkpoint.

## Stop and hand over if

- Nothing beyond the general rules in the [skills README](../README.md#rules-for-every-skill).

## Related skills

- [save-checkpoint](../save-checkpoint/SKILL.md)
- [log-and-cap-cost](../log-and-cap-cost/SKILL.md)
- [retry-failed-step](../retry-failed-step/SKILL.md)

## Example

The sanction letter has no interest rate: "I could not find the interest rate in the letter. Please enter it."
