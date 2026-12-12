---
name: prioritise-loan-prepayment
description: For a borrower with several loans and spare money, work out which loan to prepay first by the yearly return of prepaying each one after charges. Use when a borrower with more than one loan has a bonus or spare money each month.
---

# 49. Decide which loan to pay down first

| | |
|---|---|
| **Group** | D. Re-planning after an event |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.engine.prioritise_prepayment` and `loanpilot.engine.return_on_prepayment`. Tests in `tests/test_engine_replanning.py`. |

## When to use

- A borrower with two or more open loans has a bonus, savings to use, or spare money each month.
- The person asks "which loan should I pay off first?"

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| profile | borrower profile | From [build-borrower-profile](../build-borrower-profile/SKILL.md) |
| amount | rupees | The lump sum, or the spare money each month |
| emergency buffer | rupees | Savings the person wants to keep |

## Steps

1. List every open loan with its current rate, balance and months left, and the charges and lock-in the rules allow ([check-prepayment-charge-rules](../check-prepayment-charge-rules/SKILL.md)); drop loans the rules keep in a lock-in.
2. If the amount closes a loan (balance + foreclosure charge + GST), treat it as a foreclosure. If it is more than a part-prepayment can take but not enough to close the loan, drop that loan and say how much closing needs.
3. For each remaining loan, run [replan-part-prepayment](../replan-part-prepayment/SKILL.md) as if the whole amount went to that loan (reduce tenure).
4. For each loan, work out the yearly return of prepaying it: the rate at which the EMIs it frees up repay the amount put in, after the charge. This compares loans fairly whatever their months left, and can be negative when a charge costs more than the interest saved.
5. Rank the loans by that return, highest first. Where loans are within 0.10 points, a loan with no charge goes first, even past several close charged ones. Show total interest saved too, but do not rank by it: it favours loans with many years left.
6. For spare money each month, repeat the ranking each time a loan closes, since the order can change.
7. Pass the ranking to [explain-result](../explain-result/SKILL.md); the person decides.

## Output

The loans ranked by yearly return after charges, with the amount prepaid, charge, interest saved and return for each.

## Stop and hand over if

- A rule check is still uncertain and changes the order: show both orders and say the rule is unconfirmed.

## Related skills

- [replan-part-prepayment](../replan-part-prepayment/SKILL.md)
- [check-prepayment-charge-rules](../check-prepayment-charge-rules/SKILL.md)
- [compare-prepay-vs-invest](../compare-prepay-vs-invest/SKILL.md)
- [explain-result](../explain-result/SKILL.md)

## Example

DC07 (B0007): a home loan at repo + 2.65 with no charges, a car loan at 10.40% with 3.5% charges, and a personal loan at 20.45% with a 3.5% part-prepayment charge (lock-in over). On `as_of`, putting ₹3,00,000 into each loan gives: personal 15.65% a year after its charge (first), home 8.64% (second), car 8.60% (third). Ranking by total interest saved would wrongly put the home loan first (₹11.86 lakh saved, only because it has 242 months left).
