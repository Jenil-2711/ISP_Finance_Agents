# 004. Group confirmations on the dataset

**Date and day:** 11 December 2026, Day 1
**Pull request:** [Jenil-2711/ISP_Finance_Agents#5](https://github.com/Jenil-2711/ISP_Finance_Agents/pull/5)

## What changed

- The group confirmed the EMI rule as built: when a rate rise makes the EMI too small to repay the loan within the maximum tenure for its type, the EMI is raised to the smallest amount that does (D-017).
- The group decided not to cap EMI burden: the 9 borrowers who pay more than 60% of their income in EMIs stay in the dataset (D-021).
- Recorded both in the [decisions log](decisions.md) and the [data dictionary](../docs/data-dictionary.md).

## Why

Both points were left open when dataset v1 was generated (entry [003](003-synthetic-dataset-v1.md)).

## How to reproduce

No code or data changed. `pytest` still passes.

## Result

- Dataset v1 is unchanged; its checksums still match.
- No open questions remain about dataset v1. Still to verify before Day 7: the repo rate history against RBI, the RBI rules, and typical lender fees.
