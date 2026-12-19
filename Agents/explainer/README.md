# Agent 5: Explainer

It turns the Planner's recommendation and the Refinance Monitor's verdict into a plain-language explanation. **It never writes a figure**: the AI writes sentences with slots such as `{d1.rec.emi}`, and code fills each slot with the engine's exact value, marks it as an engine figure and lists where it came from ([D-046](../../project-evolution/decisions.md)). It never calculates, never changes the proposal, never decides and gives no financial, tax or legal advice: the person decides. If it cannot produce a good explanation it hands over with the engine's figures as a plain table.

## What is in this folder

| Path | What it is |
|---|---|
| [role-card.md](role-card.md) | What it may and never does, its (no) tools, how it is tested |
| [grilling-log.md](grilling-log.md) | The design questions, each with a suggested answer, asked before any code (E1 to E11) |
| [spec.md](spec.md) | The specification: problem, solution, 12 user stories, decisions, tests, out of scope |
| [tickets/](tickets/) | Seven tracer-bullet tickets (01 to 07), all done |
| [prototype/](prototype/) | The throwaway prototype: three versions of the explanation panel (we chose B, "answer card and figures") |
| [screenshots/](screenshots/) | Placeholder: the real screen (screen 7) is built in L6 |
| [reports/accuracy-report.md](reports/accuracy-report.md) | 1,483 loans and 1,000 borrowers: every figure equals the engine's and every corrupted text is refused for the right reason (scripted stand-in for the AI) |
| [reports/review.md](reports/review.md) | The independent review: 10 findings, 2 High, all fixed or stated as limits |
| [reports/retro.md](reports/retro.md) | The look-back on how we built it |

## Where the code, tests and data are

| What | Where |
|---|---|
| Code | `src/loanpilot/agents/explainer/` (`explainer.py` the agent, `slots.py` the slots, `explainer_eval.py` accuracy); shared pieces in `src/loanpilot/agents/common.py` |
| Tests | `tests/agents/explainer/` (`test_explainer.py`, `test_explainer_accuracy.py`) |
| Data | none of its own: it explains what the Planner and the Monitor produced |
| Shared words and decisions | `GLOSSARY.md`, `docs/adr/`, `docs/Design/agent-responses.md` (the standard sentences), `project-evolution/decisions.md` (D-044, D-046) |

## Run it

```bash
pip install -e ".[dev,web,mcp]"
python3 -m pytest -q tests/agents/explainer
python -m loanpilot.agents.explainer.explainer_eval
```

The second command rebuilds the accuracy report (about 40 seconds). With no live AI connected, the tests use a scripted stand-in. There is no screen for this agent yet: screen 7 is built in L6.

## Honest limits

- **No code can fully check that the AI's words are true**: calling a worse option the better one, saying a payment is lower when it is higher, or swapping "old" and "new". Slots stop a made-up figure; the sentence rule stops a real figure sitting under the wrong option's name; the AI is shown the values and the gross and net savings are separate slots; but wording remains the one thing left to the live-AI measurements (plan item 4.6).
- Tested with a scripted stand-in for the AI.
- English only; no screen yet (L6); wired into the orchestrator (19 Dec, on scripted stand-ins), which also runs the number-check step on its result.

## Next

Connect the live AI and measure it; build the real screen (L6); then the orchestrator, which runs Monitor, Scenario, Planner, Explainer and the number check as one case.
