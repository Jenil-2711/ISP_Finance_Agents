---
name: raise-refinance-alert
description: Tell the person when a refinance would pay off, once and with the numbers. Use when the offer scan finds an offer that passes the break-even check.
---

# 19. Raise a refinance alert

| | |
|---|---|
| **Group** | C. Watching |
| **Done by** | AI + Code |
| **Engine code** | Code side built and tested: `loanpilot.engine.should_alert` (when to repeat a declined alert). Writing the alert is the Refinance Monitor agent's job (Day 8). |

## When to use

- [scan-better-offers](../scan-better-offers/SKILL.md) returns at least one offer.

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| offers | list | Offers that pass the break-even check |
| past alerts | list | Saved decisions |

## Steps

1. Code: skip the alert if the same offer was already shown and the person declined it, unless the saving has grown by more than the re-alert level (see the open decision below).
2. AI: pick the best offer and write a short alert: current rate, new rate, switching cost, monthly saving, break-even month.
3. Run [verify-explanation-numbers](../verify-explanation-numbers/SKILL.md) on the alert text.
4. Send it through [request-human-approval](../request-human-approval/SKILL.md) as a suggestion, not an action.

## Output

One alert with exact numbers, or none.

## Stop and hand over if

- The numbers in the alert do not match the engine: do not send it.

## Open decision (proposed)

When to repeat an alert the person declined is not decided yet. Proposed: only if the monthly saving has grown by more than 20%. The group agreed on 12 December 2026 to use the proposed value for now; it can be changed later.

## Related skills

- [scan-better-offers](../scan-better-offers/SKILL.md)
- [recommend-refinance-decision](../recommend-refinance-decision/SKILL.md)
- [verify-explanation-numbers](../verify-explanation-numbers/SKILL.md)

## Example

"Your home loan now charges 9.40%. Moving to an 8.45% offer costs ₹X and saves ₹Y a month; you would be ahead from month Z." (X, Y and Z come from the engine.)
