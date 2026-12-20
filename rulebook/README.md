# Rulebook

The master rule book for LoanPilot's AI model and its five agents (Document Reader, Refinance Monitor, Scenario, Planner, Explainer): the rules the AI must never break, in any run and for any request, including prompt injection and PDF injection.

| File | What it is |
|---|---|
| [AGENT-RULEBOOK.md](AGENT-RULEBOOK.md) | The rule book, written to the AI ("you"). Part 3 covers prompt and PDF injection, Part 10 has each agent's own rules, Part 14 is a self-check before every output, and the appendix is a core block to paste into every agent's system prompt. |

## Status

**Written, not yet implemented** (20 Dec 2026, decision D-059). Many rules are already enforced by existing code (masking, the injection screen, output gates, slots, the case state machine, the route). Some are new and are not enforced anywhere yet. Wiring the whole book into the agents is a later task: see "Agent rule book: implementation (later)" in [docs/progress-tracker.md](../docs/progress-tracker.md).

Until then this folder is a reference. No agent prompt or code reads it.

## How it is meant to be used (when implemented)

1. The appendix's core block goes at the top of every agent's system prompt in `src/loanpilot/agents/<agent>/`.
2. Each agent's section in Part 10 is checked against its role card in `Agents/<agent-slug>/role-card.md`.
3. Rules the prompt cannot guarantee are backed by code checks and tests, as the existing guards are.

A rule book in a prompt lowers the chance that an injection works; it does not guarantee it. The code checks stay the real protection.
