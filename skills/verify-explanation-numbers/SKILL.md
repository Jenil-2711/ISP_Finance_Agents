---
name: verify-explanation-numbers
description: Find every number in the AI's explanation and check it matches the engine's output exactly. Use on every explanation and alert before the person sees it.
---

# 40. Check every number in the explanation

| | |
|---|---|
| **Group** | H. Explaining and deciding |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.guards.verify_numbers`. Tests in `tests/test_guards_and_reliability.py`. |

## When to use

- After [explain-result](../explain-result/SKILL.md) or [raise-refinance-alert](../raise-refinance-alert/SKILL.md).

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| text | text | The explanation |
| results | data | Engine output |

## Steps

1. Find every amount, percentage, month count and date in the text, and every other number above 12 or with decimals (small whole numbers such as "option 2" are prose).
2. Read units: per cent, points, months, EMIs, years (1.5 years = 18 months; a year figure that is not a whole number of months fails), lakh, lac, crore and cr. Keep minus signs (₹-4,130 is not ₹4,130).
3. Match each number to an engine value of the same kind: money with money, percentages with percentages, counts with counts, dates with dates; a number with no unit matches money or counts, never a percentage (the same value written differently, such as ₹31,361.24 and 31361.24, matches).
4. Flag any number written in words next to a unit ("twenty thousand rupees", "eighteen months", "a lakh", "half a percent"): explanations must use digits.
5. Flag any number with no match.
6. If any number fails, send the text back to the AI with the list; after three failures in a row, hand over. (The Explainer writes figures as slots that code fills, so a failure here is rare: it is the second line of defence.)

## Output

`pass`, or the list of numbers that do not match.

## Stop and hand over if

- Third failure in a row: hand over to a person.

## Related skills

- [explain-result](../explain-result/SKILL.md)
- [retry-failed-step](../retry-failed-step/SKILL.md)
- [hand-over-to-person](../hand-over-to-person/SKILL.md)

## Example

The text says "₹31,361" but the engine says ₹31,361.24: flagged, because the explanation must use the exact figure.
