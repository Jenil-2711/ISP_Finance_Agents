---
name: check-same-lender-repricing
description: For an older MCLR-linked bank loan, compare staying on MCLR with moving to the same lender's repo-linked rate, which avoids switching costs. Use for every MCLR loan in a refinance check.
---

# 35. Check repricing with the same lender

| | |
|---|---|
| **Group** | F. Refinancing and balance transfer |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.engine.same_lender_repricing`. Tests in `tests/test_rules.py`. |

## When to use

- The loan's benchmark is `mclr` (129 such loans in dataset v1).

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| loan | loan record | MCLR loan |
| rate table | table | Same lender's repo-linked spread for this loan type, `rate_table.csv` |

## Steps

1. Find the same lender's current repo-linked rate for this loan type.
2. New EMI over the same months left, and monthly saving.
3. Conversion fee: not in dataset v1; ask the person. If it is not given, stop and ask (ADR 0001): never use zero.
4. Say whether the borrower may switch: RBI lets a borrower who can prepay without charges, and is not held by a lock-in, move to the external benchmark (R6).
5. Run break-even and margin, as for a balance transfer.
6. Put the result next to the best balance-transfer offer so the person sees both.

## Output

The repricing option with its EMI, saving and break-even.

## Stop and hand over if

- The lender has no repo-linked rate for this loan type.

## Related skills

- [calculate-refinance-break-even](../calculate-refinance-break-even/SKILL.md)
- [recommend-refinance-decision](../recommend-refinance-decision/SKILL.md)
- [classify-loan-for-rules](../classify-loan-for-rules/SKILL.md)

## Example

On `as_of`, none of the 129 MCLR loans in dataset v1 gains from moving: the repo rate rose 0.75 points in October and December 2026 and MCLR has not caught up yet. The same check on April 2022 rates finds loans that would gain.
