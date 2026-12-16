# 001. Build LoanPilot, one agent for the whole loan lifecycle

**Date:** 11 December 2026 (Day 1) · **Status:** accepted · **Log entry:** D-001 · **Record:** [project-evolution/001](../../project-evolution/001-final-idea-and-repo-setup.md)

## Decision

Build **LoanPilot**, which combines two ideas into one engine: the **Dynamic Loan Planner** (compare loan options by total cost, model EMI against tenure, re-plan when the rate, income or a bonus changes) and the **Refinancing and Balance-Transfer Agent** (compare the current loan with market rates, check whether switching saves money after all costs, alert at the break-even point).

## Options considered

Chosen over the **Personal Tax and Cash-Flow Agent** and the **Crypto Arbitrage Detector**.

## Why

It fits the lending area of the course, its calculations are exact and testable, and it gives a clear live demo.

## Consequences

- One principle governs the design: *the AI reasons, code enforces, humans decide.* Every number comes from tested code.
- Five agents share the work: Document Reader, Refinance Monitor, Scenario, Planner, Explainer. The Scenario agent was added on 11 Dec (D-009) because the Planner needs "what if" cases priced by the engine first.
- Business loans (small-enterprise term loans) are in scope (D-008), because the prepayment rules treat them differently.
- The Document Reader was built first (D-036), because the borrower's papers come before any calculation.
- Out of scope: applying for or moving a loan, live bank rates, personalised advice, real customer data.
