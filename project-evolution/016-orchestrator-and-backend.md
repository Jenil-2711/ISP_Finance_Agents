# 016. The orchestrator and the backend

**Date and day:** 19 December 2026, Day 9
**Pull request:** none yet

## What changed

- **Orchestrator** (`src/loanpilot/workflow/orchestrator.py`): one event goes in, one proposal comes out for a person. It runs the agents as one case along a fixed route per event (D-049), stops at the person's approval, and never calculates. Approving or changing records the decision (skill 42) and saves the plan as the baseline (skill 43); every failure ends in a hand-over with a saved checkpoint; `recover` hands over a case cut off by a restart and `resume` runs it again. Nothing in it can move money or switch a loan.
- **Route rule D-048** (`workflow/routing.py`): a refinance case goes from the Monitor straight to the Explainer, and a `borrower_question` carries a `topic`. The Explainer and the number check stay mandatory.
- **One SQLite file for everything** (`workflow/sqlite_store.py`): the same methods as the JSON store (so every agent's hand-over works unchanged), plus cases, the live trace, the figures behind a proposal, the person's own values and the day's spending. Decisions, baselines and checkpoints are never edited and never hold personal data.
- **Backend** (`src/loanpilot/backend/`): one FastAPI app for all the agents, with the Document Reader's routes included unchanged. Endpoints for borrowers, loans, charts, rules, events, cases, the live stream (server-sent events), the person-only decision, resume, the values only a person can give, and health. Run it with `uvicorn loanpilot.backend.app:app`.
- **Demo model** (`backend/demo_model.py`): with no AI key the case agents run on a labelled scripted stand-in, and the app says so. Every figure still comes from the engine and every check still runs.
- Tests: 89 new (store 12, route 5, orchestrator 44, backend 28); 1,118 in all. A real server was also started, killed with `kill -9` in the middle of a case, restarted on the same file, and the case was recovered and resumed to the same recommendation.

## Why

Plan items 5.1 to 5.5 (orchestration and approval) and 6.1 to 6.3 (backend, live stream, storage). Joining the five agents is the step that turns separate agents into a team.

## Honest limits

- Everything ran on a scripted stand-in for the AI. Nothing here shows how the live AI behaves; the live checks (4.6) are still to do.
- Resume re-runs the analysis from the start rather than restoring it.
- Letters are not run by the orchestrator.
- No screens other than the Document Reader's yet.

## How to reproduce

```bash
pip install -e ".[dev,web,mcp]"
python3 -m pytest -q
uvicorn loanpilot.backend.app:app
```

## Result

All 1,118 tests pass; the secret scan is clean.
