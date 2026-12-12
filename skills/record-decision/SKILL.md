---
name: record-decision
description: Save every decision with what was shown, what was chosen, who chose and why. Use after every approval, override or rejection.
---

# 42. Record the decision

| | |
|---|---|
| **Group** | H. Explaining and deciding |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.store.Store.record_decision` (JSON files for now; Supabase when deployed). Tests in `tests/test_guards_and_reliability.py`. |

## When to use

- After [request-human-approval](../request-human-approval/SKILL.md) or [confirm-loan-details](../confirm-loan-details/SKILL.md).

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| decision | record | The person's answer |
| context | data | The options and numbers shown |

## Steps

1. Save: time, borrower, loan, event, options shown, AI recommendation, option chosen, reason, and the engine and dataset versions.
2. Never save personal data: check every key and value, numbers included, with [mask-personal-data](../mask-personal-data/SKILL.md), using the borrower's known names and addresses, and refuse the record if anything would be hidden.
3. Never edit an old decision; add a new one instead.

## Output

A decision record with an ID.

## Stop and hand over if

- Saving fails: tell the person the decision was not saved; do not continue as if it were.

## Related skills

- [request-human-approval](../request-human-approval/SKILL.md)
- [save-plan-baseline](../save-plan-baseline/SKILL.md)
- [log-and-cap-cost](../log-and-cap-cost/SKILL.md)

## Example

DEC-0001: DC01, refinance check, recommended "negotiate", person chose "switch", reason "lender refused to match".
