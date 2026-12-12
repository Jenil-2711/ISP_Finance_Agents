---
name: save-checkpoint
description: Save where a run has got to (inputs, completed skills, results) so it can resume or be inspected. Use after each completed skill and before any hand-over.
---

# 47. Save a checkpoint

| | |
|---|---|
| **Group** | I. Safety and reliability |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.store.Store.save_checkpoint`, `last_checkpoint`, and `loanpilot.agent.next_skill` for resuming. Tests in `tests/test_guards_and_reliability.py`. |

## When to use

- After each skill completes; before a hand-over; at the end of a scheduled check (saves the last check date).

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| run state | data | Inputs, skills done, results |

## Steps

1. Save the run ID, borrower, event, the list of skills done and their results.
2. Save only masked data (checked as for decisions, with the borrower's known names and addresses).
3. Keep each run's checkpoints apart, numbered in order (run `RUN1` never picks up `RUN1-A`).
4. On resume, start from the first skill not done.

## Output

A checkpoint record.

## Stop and hand over if

- Nothing beyond the general rules in the [skills README](../README.md#rules-for-every-skill).

## Related skills

- [hand-over-to-person](../hand-over-to-person/SKILL.md)
- [detect-benchmark-change](../detect-benchmark-change/SKILL.md)
- [detect-life-events](../detect-life-events/SKILL.md)

## Example

A run stops after the break-even step; on resume it starts at recommend-refinance-decision.
