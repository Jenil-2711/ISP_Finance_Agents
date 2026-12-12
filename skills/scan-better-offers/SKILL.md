---
name: scan-better-offers
description: Check current balance-transfer offers against a borrower's existing loan to see if any could save money. Use on every scheduled check.
---

# 18. Scan for a better deal

| | |
|---|---|
| **Group** | C. Watching |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.engine.scan_offers`. Tests in `tests/test_engine_watching.py`. |

## When to use

- On each scheduled check, and when the rate table or offers change.

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| loan | loan record | An open loan |
| offers | table | `loan_offers.csv` |
| date | date | `as_of` |

## Steps

1. Use [compare-loan-offers](../compare-loan-offers/SKILL.md) with the loan's balance, remaining tenure and type, balance-transfer offers only.
2. The foreclosure charge on the old loan is the one the rules allow (from the rule-checked loan position), never the raw contract charge.
3. If the rules keep the loan in a lock-in, stop: a balance transfer closes the old loan, which is not allowed yet.
4. Keep offers whose rate is lower than the loan's rate in force today (after any reset this month, not the rate of the EMI period already running).
5. For each, run [calculate-refinance-break-even](../calculate-refinance-break-even/SKILL.md).
6. Keep only offers that pass [check-break-even-margin](../check-break-even-margin/SKILL.md).

## Output

A short list of offers worth showing, with saving and break-even month; or "no better deal".

## Stop and hand over if

- Loan has only a few months left (see the open decision): refinancing rarely pays; report "no better deal" with the reason.

## Open decision (proposed)

The minimum months left worth scanning is not decided yet. Proposed: 12 months. The group agreed on 12 December 2026 to use the proposed value for now; it can be changed later.

## Related skills

- [compare-loan-offers](../compare-loan-offers/SKILL.md)
- [calculate-refinance-break-even](../calculate-refinance-break-even/SKILL.md)
- [raise-refinance-alert](../raise-refinance-alert/SKILL.md)

## Example

DC01's best regular balance-transfer offer is 8.45% against its current 9.40%.
