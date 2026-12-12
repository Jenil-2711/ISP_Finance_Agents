---
name: detect-life-events
description: Find new income changes, bonuses and part-prepayments for a borrower since the last check. Use on every scheduled check and when the person reports an event.
---

# 17. Pick up life events

| | |
|---|---|
| **Group** | C. Watching |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.engine.new_events`. Tests in `tests/test_engine_watching.py`. |

## When to use

- On each scheduled check; when the person tells LoanPilot about a change.

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| borrower_id | text | The borrower |
| last check date | date | Saved checkpoint |
| events | table | `life_events.csv` |

## Steps

1. List the borrower's events after the last check, in date order.
2. For `income_change`, read `new_monthly_net_income_inr`.
3. For `bonus`, read `amount_inr`.
4. For `part_prepayment`, read `amount_inr`, the `loan_id` and `prepayment_option` (`reduce_tenure` or `reduce_emi`).
5. Pass each event to [choose-calculations-for-event](../choose-calculations-for-event/SKILL.md).

## Output

A dated list of events with their values.

## Stop and hand over if

- An event has a missing amount or an unknown type: ask the person.

## Related skills

- [choose-calculations-for-event](../choose-calculations-for-event/SKILL.md)
- [replan-income-drop](../replan-income-drop/SKILL.md)
- [compare-prepay-vs-invest](../compare-prepay-vs-invest/SKILL.md)
- [replan-part-prepayment](../replan-part-prepayment/SKILL.md)

## Example

DC04 (B0004): a bonus of ₹3,00,000 on 28 November 2026.
