# Look back: building the Document Reader with the spec-driven procedure

Date: 15 December 2026. Agent built: the Document Reader (agent 1 of 5). Procedure: grill, prototype, spec, tickets, build, review, look back.

## What went well

- **Grilling found a real conflict before any code.** Your answer to Q8 ("never assume a value, not even zero") reversed an earlier group decision (D-024, zero MCLR repricing fee). It became ADR 0001, and the engine now stops and asks instead of defaulting to zero. Without the grilling this would have surfaced as a wrong number later.
- **The prototype settled a question words could not.** Three versions of the confirmation screen, one picked (B, paper beside the details) in a minute.
- **Small tickets kept each step testable.** Seven tickets, each finished and committed on its own: 60 letters, the reader, missing fields, stop conditions, confirmation, screen, accuracy report. 450 tests pass.
- **Code limits the AI.** A citation that is not really in the letter is never trusted; a missing field never carries a value; the borrower's name is hidden by code before the model sees anything.

## What went wrong, and the fix

| What happened | Why it matters | Fix for next time |
|---|---|---|
| I assumed the first agent was the Refinance Monitor and built nine questions on it. You corrected it at Q1. | A wrong root question wastes a whole round. | Grill the root decision alone first (which agent, for whom), then the branches. |
| I wrote "58 letters" from memory. The data has 60. | A number from notes is not a fact. | Count from the data before writing a number into a spec. A test now asserts 60. |
| Some old tests relied on the zero default I had just banned. | A decision that reverses old behaviour breaks old tests. | After every ADR that supersedes a decision, search the code and tests for the old behaviour. |
| The accuracy report reads 100%. | It was measured with a scripted stand-in, not the live AI, so it proves the code around the model, not the model. | The report says so. Re-run it with the live AI before the Expo. |

## Improvements to the way we work

1. **Navigation.** `CLAUDE.md` now points to `GLOSSARY.md`, `docs/adr/`, the plan and the tracker, so a new session starts oriented.
2. **Automated checks.** `pytest` is the only guardrail. The repository has no CI and no pre-commit hook, so a failing test can still be pushed. Add a GitHub Actions job that runs `pytest`.
3. **Live-AI measurement.** Add a small script that runs the accuracy report against the real model and records the result next to the scripted one.
4. **Steering.** Keep `CLAUDE.md` short. Decisions belong in `docs/adr/` and `project-evolution/decisions.md`, not in prompts.
5. **Context.** The build ran in one long session. Start a fresh session per ticket once the agent work resumes (the next four agents), with the spec and tickets as the only input.

## Next agents

Refinance Monitor, Scenario, Planner, Explainer: grill each one first (the parked answers on verdicts, the margin check and teaser offers are already recorded), then spec, tickets, build.
