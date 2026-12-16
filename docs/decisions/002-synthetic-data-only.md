# 002. Use synthetic data only

**Date:** 11 December 2026 (Day 1) · **Status:** accepted · **Log entries:** D-002, D-004, D-005, D-006, D-007, D-011, D-014, D-015 · **Record:** [project-evolution/002](../../project-evolution/002-synthetic-data-design.md)

## Decision

Every borrower, loan, lender, spread, fee and offer is made up. The only real data is the public **RBI repo-rate history** (D-004). Borrowers are identified by ID only, with no names, phone numbers or exact addresses, and lender names are fictional (D-014).

## Why

Real loan data is confidential and cannot be obtained, and must not be used. Using the real repo history keeps the rate story in the demo honest.

## How the made-up data is shaped

- A floating loan's rate is **benchmark plus the loan's own spread** (D-005). A repo-rate change moves every repo-linked loan equally, so real refinancing savings come from the spread gap. The Refinance Monitor only makes sense if the data works this way.
- Resets are **calculated** from the benchmark and each loan's reset frequency, not stored; values that can be calculated (total EMIs, credit score band) are not stored (D-006). One source of truth.
- Older MCLR-linked loans from 1 April 2016 are included (D-007), because long home loans taken before October 2019 are still on MCLR.
- Rules live in tested code, not in the data; the data holds only contract terms (D-011).
- The repo history comes from a Shriram Finance article that compiles RBI's decisions, marked "to verify" against RBI (D-015).

## Consequences

- No live rate feed; market rates come from a synthetic rate table.
- Dataset v1 was generated before the rules were checked, so some contracts break them (flagged by the engine, never applied).
- Stated honestly in every presentation: the data is synthetic and the app is not financial advice.
