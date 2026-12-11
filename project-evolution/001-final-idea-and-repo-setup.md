# 001. Final idea chosen and repository set up

**Date and day:** 11 December 2026, Day 1
**Pull request:** [Jenil-2711/ISP_Finance_Agents#2](https://github.com/Jenil-2711/ISP_Finance_Agents/pull/2)

## What changed

- Chose the final project: **LoanPilot**, which combines the Dynamic Loan Planner and the Loan Refinancing and Balance-Transfer Agent into one engine.
- Rewrote the README around LoanPilot.
- Added design documents in `docs/`: problem statement, architecture, formulas and rules, and the Day 1 to Day 14 plan.
- Added this `project-evolution/` folder.
- Set up the Python project: `pyproject.toml`, the `loanpilot` package, a first test and a `data/` folder.
- Added a `.gitignore` so secrets, virtual environments and build files are never committed, and the MIT licence.

## Why

The README described the project in general terms. Once the idea was final, the repository needed to describe LoanPilot and be ready for building. The reasons for choosing the loan idea are in the [decisions log](decisions.md) (D-001).

## How to reproduce

```bash
git checkout a5b6d52
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

## Result

- The repository describes LoanPilot, with its design in `docs/`.
- `pytest`: 1 test passed.
- Open decisions recorded: which AI model and API to use, the user interface, and which document formats to accept.
