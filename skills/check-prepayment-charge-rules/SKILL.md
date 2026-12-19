---
name: check-prepayment-charge-rules
description: Decide, with one tested function per rule, whether a part-prepayment or foreclosure charge may be charged on a loan, and how much. Use before any prepayment, foreclosure or refinance calculation.
---

# 37. Check whether a prepayment or foreclosure charge is allowed

| | |
|---|---|
| **Group** | G. Rule checks |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.rules.prepayment_charge`. Tests in `tests/test_rules.py`. |

## When to use

- Before [replan-part-prepayment](../replan-part-prepayment/SKILL.md), [compare-prepay-vs-invest](../compare-prepay-vs-invest/SKILL.md) or [calculate-switching-cost](../calculate-switching-cost/SKILL.md).

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| rule category | result | From [classify-loan-for-rules](../classify-loan-for-rules/SKILL.md) |
| contract charges | % | `part_prepayment_charge_pct`, `foreclosure_charge_pct`, `lock_in_months` |
| date | date | When the money would be paid |
| kind | text | `part_prepayment` or `foreclosure` |

## Steps

1. **Floating, individual, non-business:** no charge and no lock-in (R1 before 2026; R2 for loans sanctioned or renewed from 1 January 2026).
2. **Floating, business, sanctioned from 1 January 2026 (R5):** no charge for commercial banks and NBFC-UL; no charge up to ₹50 lakh sanctioned for small finance banks and NBFC-ML; otherwise the disclosed contract charge. Where no charge is allowed, no lock-in either. The NBFC layer comes from `LENDER_LAYERS` (D-025); an unknown layer hands over.
3. **Floating business loans before 2026, and fixed-rate loans (R4):** the disclosed contract charge applies.
4. Check the lock-in, where one may apply: if the date is within `lock_in_months` of sanction, record that.
5. Charge = amount prepaid (or outstanding, for foreclosure) × the allowed %, plus 18% GST (R8), or zero.
6. Return the result with the rules used and their status (`verified` or `secondary sources only`).

## Output

Allowed or not, the %, the charge and its GST in rupees, the lock-in status, the rules applied and their status.

## Stop and hand over if

- The lender's NBFC layer is unknown: hand over.
- A rule that is not fully verified (R8) changes the recommendation: say so to the person.

## Open decision (proposed)

The NBFC layer of each made-up lender (D-025) is Claude's proposal. GST (R8) rests on lender and tax sources until a CBIC notification is checked (D-026). The group agreed on 12 December 2026 to use the proposed value for now; it can be changed later.

## Related skills

- [classify-loan-for-rules](../classify-loan-for-rules/SKILL.md)
- [flag-rule-breaches](../flag-rule-breaches/SKILL.md)
- [calculate-switching-cost](../calculate-switching-cost/SKILL.md)

## Example

DC03 (fixed personal loan): prepaying ₹1,00,000 costs ₹3,966.19 (the charge and its GST are taken out of the ₹1,00,000, so ₹96,033.80 reaches the loan); the 12-month lock-in ended on 12 September 2026. DC04 (floating home loan): no charge (R1). DC08 (₹25 lakh floating business loan from an NBFC-ML, 2026): no charge and no lock-in (R5), whatever its contract says.
