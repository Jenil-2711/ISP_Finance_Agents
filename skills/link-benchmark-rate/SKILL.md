---
name: link-benchmark-rate
description: Connect a floating-rate loan to its benchmark history (repo, MCLR or lender reference rate), its spread and its reset dates. Use once per floating loan.
---

# 06. Link a floating loan to its benchmark

| | |
|---|---|
| **Group** | A. Taking in a loan |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.engine.link_benchmark` (on top of `RateSource` and `RateTerms`). Tests in `tests/test_engine_watching.py`. |

## When to use

- A confirmed loan has `rate_type = floating`.

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| loan | loan record | `loans.csv` |
| benchmark history | table | `benchmark_rates.csv` (repo) and `lender_internal_rates.csv` (MCLR, reference rate) |

## Steps

1. Read the loan's benchmark type, spread and reset frequency.
2. For `repo`, use the RBI repo rate history in `benchmark_rates.csv`.
3. For `mclr` or `lender_reference_rate`, use that lender's own series in `lender_internal_rates.csv`.
4. Build the loan's `RateTerms`: lender, sanction date, rate type, benchmark type, spread, reset frequency.
5. Check that the benchmark history covers the sanction date; if not, stop.
6. Work out the sanction rate (benchmark on the sanction date + spread) and compare it with any rate stated in the document.

## Output

The loan's `RateTerms`, ready for [calculate-next-reset-rate](../calculate-next-reset-rate/SKILL.md) and the simulation.

## Stop and hand over if

- The benchmark history does not cover the sanction date.
- The calculated sanction rate differs from the rate in the document: ask the person.

## Related skills

- [calculate-next-reset-rate](../calculate-next-reset-rate/SKILL.md)
- [detect-benchmark-change](../detect-benchmark-change/SKILL.md)

## Example

DC05 (LN00005): repo + 2.95, sanctioned 18 Nov 2021 when repo was 4.00%, so the sanction rate is 6.95%.
