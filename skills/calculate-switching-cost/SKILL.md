---
name: calculate-switching-cost
description: Add up everything a balance transfer costs: the new processing fee, other charges, GST once verified, and any foreclosure charge on the old loan. Use for every refinance check.
---

# 32. Add up the cost of switching

| | |
|---|---|
| **Group** | F. Refinancing and balance transfer |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.engine.switching_cost` (the allowed foreclosure % comes from the rule check, skill 37). Tests in `tests/test_engine_watching.py`. |

## When to use

- Checking any balance-transfer offer.

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| old loan | loan record | Balance and contract charges |
| offer | offer record | `loan_offers.csv` |
| rule result | result | From [check-prepayment-charge-rules](../check-prepayment-charge-rules/SKILL.md) |

## Steps

1. New processing fee = balance × `processing_fee_pct`, kept between `processing_fee_min_inr` and `processing_fee_max_inr`.
2. Add the offer's `other_charges_inr` (legal, valuation, stamp duty).
3. Foreclosure charge on the old loan = balance × `foreclosure_charge_pct`, but **only if the rules allow it**; otherwise zero.
4. Add 18% GST on the processing fee and the foreclosure charge (R8, D-026). Other charges are taken as given.
5. Refuse negative amounts or charges. Return each part and the total.

## Output

Switching cost, split into fee, other charges, foreclosure charge and GST.

## Stop and hand over if

- The rule check is uncertain: show the cost with and without the foreclosure charge.

## Related skills

- [check-prepayment-charge-rules](../check-prepayment-charge-rules/SKILL.md)
- [calculate-refinance-break-even](../calculate-refinance-break-even/SKILL.md)

## Example

DC02: a home balance transfer costs at least ₹12,000 (₹10,000 other charges plus a minimum ₹2,000 fee).
