---
name: flag-rule-breaches
description: Spot contract charges or offer terms that the rules do not allow, such as a prepayment charge on a floating personal-purpose loan. Use when a loan is confirmed and when offers are compared.
---

# 38. Flag a charge or term that breaks the rules

| | |
|---|---|
| **Group** | G. Rule checks |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.rules.find_breaches`. Tests in `tests/test_rules.py`. |

## When to use

- After a loan is confirmed; when offers are compared.

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| loan or offer | record | Contract terms |
| rule category | result | Classification |

## Steps

1. Run [check-prepayment-charge-rules](../check-prepayment-charge-rules/SKILL.md) for part-prepayment and foreclosure.
2. If the contract states a charge that the rules say is not allowed, record a breach.
3. If the contract has a lock-in where the rules allow no charge, record a breach (R2, R5).
4. Check external benchmark linking: a bank's floating loan sanctioned from 1 October 2019 must not be on MCLR (R6).
5. Write each breach with the rule, the contract term and the rule's status.

## Output

A list of possible breaches, each marked as a flag for the person, not a legal finding.

## Stop and hand over if

- Nothing beyond the general rules in the [skills README](../README.md#rules-for-every-skill).

## Related skills

- [check-prepayment-charge-rules](../check-prepayment-charge-rules/SKILL.md)
- [explain-result](../explain-result/SKILL.md)

## Example

DC08: its 3.5% part-prepayment and foreclosure charges and 6-month lock-in are all flagged under R5. Across dataset v1, 20 of the 24 floating business loans sanctioned in 2026 are flagged the same way, because the data was generated before the rules were checked.
