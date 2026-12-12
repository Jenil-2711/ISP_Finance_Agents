---
name: compare-loan-offers
description: Filter offers the borrower is eligible for and rank them by total cost, flagging teaser offers. Use when choosing a new loan or a balance transfer.
---

# 13. Compare loan offers on total cost

| | |
|---|---|
| **Group** | B. Planning |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.engine.compare_offers`. |

## When to use

- Choosing a new loan; looking for a balance transfer.

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| need | amount, tenure, loan type | The person or the current loan |
| offers | table | `loan_offers.csv` |
| credit score | number | Borrower profile |
| date | date | Usually `as_of` |

## Steps

1. Keep offers of the same loan type (and `is_balance_transfer = true` for a transfer).
2. Drop offers not valid on the date (`valid_from` to `valid_to`).
3. Drop offers where the score is below `min_credit_score`, or the tenure is above `max_tenure_months`.
4. For each remaining offer, work out its rate (benchmark + spread, or fixed rate), EMI and [calculate-total-cost](../calculate-total-cost/SKILL.md).
5. Rank by total cost, not by headline rate.
6. Mark teaser offers (`is_teaser = true`) and show their extra fees.

## Output

A ranked table: offer, lender, rate, EMI, fees, total cost, and a teaser flag; plus the offers dropped and why.

## Stop and hand over if

- No offer is eligible: say so; do not stretch the rules.

## Related skills

- [calculate-total-cost](../calculate-total-cost/SKILL.md)
- [scan-better-offers](../scan-better-offers/SKILL.md)
- [recommend-loan-plan](../recommend-loan-plan/SKILL.md)

## Example

DC06: OF0211 has the lowest headline rate (8.35%) but ranks below the 8.45% offer on total cost.
