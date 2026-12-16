# LoanPilot

An AI agent that plans a loan, re-plans it when life changes, and says whether switching lenders really saves money. Principle: **the AI reasons, code enforces, humans decide.**

## Agent skills

### Issue tracker

Specs and tickets live as local markdown files in `Agents/<agent-slug>/` (spec.md and tickets/). See `docs/agents/issue-tracker.md`.

### Triage labels

Default labels (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See `docs/agents/triage-labels.md`.

### Domain docs

Single context: `GLOSSARY.md` and `docs/adr/` at the repo root. Read them before you start; if you are about to go against a decision, say so and never do it silently. See `docs/agents/domain.md`.

## Project facts every session should know

- Money uses decimal arithmetic. Every number the person sees comes from tested code in `src/loanpilot/engine/`, never from the AI.
- Dataset v1 in `data/v1/` is frozen: never edit it by hand.
- Run `python3 -m pytest -q` before saying anything is done.
- Agent code is in `src/loanpilot/agents/<agent>/`, its tests in `tests/agents/<agent>/`, everything else about it in `Agents/<agent-slug>/` (see `Agents/README.md`).
- Tools are read-only and gated (`src/loanpilot/tools.py`, `output_gates.py`); values only a person can give are never tool inputs (ADR 0001). The MCP server and its safety card: `docs/mcp/`.
- Master plan: `docs/plan.md`. Status: `docs/progress-tracker.md`.
