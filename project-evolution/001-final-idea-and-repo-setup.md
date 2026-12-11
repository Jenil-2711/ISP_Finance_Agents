# 001. Final idea chosen and repository set up

**Date and day:** 11 December 2026, Day 1

## What changed

- Chose the final project: **LoanPilot**, which combines the Dynamic Loan Planner and the Loan Refinancing and Balance-Transfer Agent into one engine.
- Rewrote the README around LoanPilot: problem, features, core principle, data, layout, getting started and disclaimer.
- Added design documents in `docs/`: problem statement, architecture, formulas and rules, and the Day 1 to Day 14 plan.
- Added this `project-evolution/` folder to record every change.
- Set up the Python project: `pyproject.toml`, the `loanpilot` package, a first test and a `data/` folder.
- Added a `.gitignore` so secrets, virtual environments and build files are never committed.
- Added the MIT licence.

## Why

The README described the project in general terms ("We are choosing a real finance workflow…"). Now that the idea is final, the repository should describe LoanPilot and be ready for building.

Of the three shortlisted ideas (Personal Tax and Cash-Flow Agent, Loan Lifecycle Agent, Crypto Arbitrage Detector), the loan idea was chosen because it fits the lending area of the course, its calculations are exact and testable, and it gives a clear live demo.

## Files affected

- `README.md` (rewritten)
- `docs/problem-statement.md`, `docs/architecture.md`, `docs/assumptions-and-rules.md`, `docs/plan.md` (new)
- `project-evolution/README.md`, `project-evolution/001-final-idea-and-repo-setup.md` (new)
- `pyproject.toml`, `src/loanpilot/__init__.py`, `tests/test_package.py`, `data/README.md` (new)
- `.gitignore`, `LICENSE` (new)

## Pull request

[Jenil-2711/ISP_Finance_Agents#2](https://github.com/Jenil-2711/ISP_Finance_Agents/pull/2)

## Notes or lessons

- Open decisions: which AI model and API to use, the user interface, and which document formats to accept.
- The Indian rules in `docs/assumptions-and-rules.md` are marked "To verify" and must be checked against official RBI sources before they are coded.
