---
name: calculate-total-cost
description: Add up all EMIs, fees and charges to get a loan's total cost and total interest. Use to compare loans and offers on what they really cost.
---

# 10. Calculate the total cost of a loan

| | |
|---|---|
| **Group** | B. Planning |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.engine.total_cost` and `loanpilot.engine.processing_fee`. |

## When to use

- Comparing offers, comparing plans, or showing the person what a loan really costs.

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| schedule | table | From [build-amortisation-schedule](../build-amortisation-schedule/SKILL.md) |
| processing fee | rupees | Fee rule: amount × fee %, kept between the minimum and maximum |
| other charges | rupees | Legal, valuation, stamp duty |

## Steps

1. Sum every payment in the schedule.
2. Work out the processing fee: amount × `processing_fee_pct`, raised to `processing_fee_min_inr` or cut to `processing_fee_max_inr` if needed.
3. Add 18% GST on the processing fee (R8, D-026). Other charges (legal, valuation, stamp duty) are taken as given.
4. Total cost = sum of payments + processing fee + GST on it + other charges.
5. Total interest = sum of payments − principal.

## Output

Total cost, total interest, total fees, and whether GST is included.

## Stop and hand over if

- A fee value is missing: show the total as incomplete and say which fee is missing.

## Related skills

- [build-amortisation-schedule](../build-amortisation-schedule/SKILL.md)
- [compare-loan-offers](../compare-loan-offers/SKILL.md)
- [calculate-switching-cost](../calculate-switching-cost/SKILL.md)

## Example

DC06: the teaser at 8.35% has a 1.40% fee and ₹32,000 other charges; its total cost is higher than the 8.45% offer with a 0.35% fee.
