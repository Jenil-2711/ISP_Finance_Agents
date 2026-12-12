---
name: confirm-loan-details
description: Show the extracted or entered loan details to the person, with sources, and let them confirm or correct each one. Use before any calculation is run on a new loan.
---

# 04. Confirm the loan details

| | |
|---|---|
| **Group** | A. Taking in a loan |
| **Done by** | Person |
| **Engine code** | Planned (Day 11): a screen in the user interface. |

## When to use

- After a loan has been read or entered and checked, before any calculation uses it.

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| loan | loan record | Output of [validate-loan-details](../validate-loan-details/SKILL.md) |
| problems | list | Any problems found by the checks |

## Steps

1. Show every field with its value and, for document-read values, the citation it came from.
2. Highlight fields marked `missing`, `uncertain` or with a problem from the checks.
3. Let the person confirm, edit or fill in each field.
4. Run [validate-loan-details](../validate-loan-details/SKILL.md) again on the edited record.
5. Repeat until the record is valid and the person presses Confirm.
6. Save which fields the person changed, then [record-decision](../record-decision/SKILL.md).

## Output

A confirmed loan record, marked as confirmed by the person, with the time.

## Stop and hand over if

- The person cancels: the loan is not used.

## Related skills

- [validate-loan-details](../validate-loan-details/SKILL.md)
- [record-decision](../record-decision/SKILL.md)
- [request-human-approval](../request-human-approval/SKILL.md)

## Example

The AI read the spread as 3.04%. The person corrects it to 3.40% from the letter. The change is saved with the reason "misread".
