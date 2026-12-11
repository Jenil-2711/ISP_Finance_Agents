# 002. Synthetic dataset designed

**Date and day:** 11 December 2026, Day 1
**Pull request:** [Jenil-2711/ISP_Finance_Agents#3](https://github.com/Jenil-2711/ISP_Finance_Agents/pull/3)

## What changed

- Wrote the [data dictionary](../docs/data-dictionary.md): every file, column, unit and range of synthetic dataset v1, and how it is kept fixed and tested.
- Wrote the [demo cases](../docs/demo-cases.md): 8 hand-built borrowers for the Expo demo.
- Updated the design:
  - A floating loan's rate is a benchmark plus the loan's own spread. The benchmark is the real RBI repo rate, or a made-up MCLR or lender reference rate for older bank loans and for non-bank lenders.
  - Rate resets are calculated, not stored as events.
  - Business loans (small-enterprise term loans) are now in scope.
  - A new **Scenario** agent sets up "what if" cases for the Planner.
- Updated the README, problem statement, architecture, rules and plan to match.
- Restructured this folder: a milestones table, one template for every entry, an `assets/` folder with one subfolder per entry, and a [decisions log](decisions.md).

## Why

LoanPilot needs a large, realistic dataset to build and test on. Real loan data is confidential and cannot be obtained, so the data is synthetic. It is designed fully before generation so that the whole project uses one dataset. The first design had flaws that would have shown up in the Refinance Monitor; the reasons for each change are in the [decisions log](decisions.md) (D-002 to D-014).

## How to reproduce

Nothing is generated in this step. Read [`docs/data-dictionary.md`](../docs/data-dictionary.md) and [`docs/demo-cases.md`](../docs/demo-cases.md).

## Result

- Data dictionary and demo cases written, waiting for the group's approval.
- Still open before generation:
  - The RBI repo rate history: this session cannot reach rbi.org.in, so the values must come from a copy of RBI's data.
  - The `as_of` date (proposed: 11 December 2026).
  - The items marked "to confirm" and "to verify" in the data dictionary.
