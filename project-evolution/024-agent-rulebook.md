# 024. The master rule book for the AI and the agents (written, not yet implemented)

**Date and day:** 20 December 2026, Day 10
**Pull request:** see the pull request that adds this entry

## What changed

- New folder `rulebook/` with `AGENT-RULEBOOK.md`: the master rule book written to the AI model and its five agents. It sets who may instruct the AI (only the rule book, the system prompt, the role card and the orchestrator's request; everything read is data), how to treat prompt and PDF injection, and the rules on numbers, missing values, privacy, tools, the route and the person's decision, recommendations and words. It has one section per agent, the fixed limits, the RBI rules, a self-check before every output and a core block to paste into every agent's system prompt.
- `rulebook/README.md` says what the folder is and that the book is not wired in yet.
- A later task in `docs/progress-tracker.md`: "Agent rule book: implementation (later, not started)".
- Decision D-059; the folder is listed in the main README's layout.

## Why

The owner wants the model and the agents harnessed so that nothing wrong happens under any circumstance, including prompt injection and PDF injection. Writing every rule in one place first makes the implementation a checklist.

## Honest limits

- No code, prompt or test changed: no agent reads the rule book yet.
- Some rules are new and are not enforced anywhere today; they are listed in the tracker task.
- A rule book in a prompt lowers the chance that an injection works; it does not guarantee it. The existing code checks remain the real protection.

## How to reproduce

Read `rulebook/AGENT-RULEBOOK.md`.

## Result

The rule book is in the repository as a reference. The repository map was regenerated for the new files.
