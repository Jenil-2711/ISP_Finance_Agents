---
name: classify-loan-for-rules
description: Decide which Indian rules apply to a loan from its type, purpose, rate type, sanction date and lender type. Use once per loan, and again if the loan is renewed or switched.
---

# 05. Work out the loan's rule category

| | |
|---|---|
| **Group** | A. Taking in a loan |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.rules.classify`. Each rule carries its status (R1–R7 verified, R8 secondary sources only). Tests in `tests/test_engine_watching.py`. |

## When to use

- Once a loan is confirmed, before any prepayment, foreclosure or refinance check.

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| loan | loan record | `loans.csv` or a confirmed loan |
| lender_type | text | `lenders.csv` |

## Steps

1. Read the loan's rate type (fixed or floating), purpose (personal or business), sanction date and lender type.
2. Note whether the loan is for business. All borrowers are individuals; the loan's purpose, not the borrower's job, decides whether the business rules apply.
3. Note whether the loan was sanctioned on or after 1 January 2026 (the RBI 2025 Prepayment Charges Directions).
4. Note whether a bank loan sanctioned before 1 October 2019 may still be on MCLR (external benchmark rule).
5. Floating personal-purpose loans get R1 (and R2 from 2026) and R3 (reset choices); floating business loans get R5 from 2026 and R4 before; fixed loans get R4. Floating loans also get R6 (banks) or R7 (others); every loan gets R8.
6. Return the category and the list of rules from `docs/assumptions-and-rules.md` that apply, each with its status (R1–R7 verified, R8 secondary sources only).

## Output

A rule category, for example `floating / individual / non-business / sanctioned after 1 Jan 2026 / NBFC`, and the list of applicable rules with their status.

## Stop and hand over if

- The purpose is unclear (personal or business): ask the person. The answer changes which rules apply.

## Related skills

- [check-prepayment-charge-rules](../check-prepayment-charge-rules/SKILL.md)
- [flag-rule-breaches](../flag-rule-breaches/SKILL.md)
- [check-same-lender-repricing](../check-same-lender-repricing/SKILL.md)

## Example

Demo case DC08 (LN00010): a floating business loan from an NBFC, sanctioned 16 Feb 2026. Rules: R5, R7, R8. No R3: the reset choices cover personal-purpose loans only.
