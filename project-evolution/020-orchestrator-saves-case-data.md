# 020. The orchestrator saves what screens 4 to 8 will show

**Date and day:** 19 December 2026, Day 9
**Pull request:** none yet

## What changed

Additive changes to the orchestrator and the demo model, so that the case pages can show a finished case later and show only the engine's own figures. Nothing the agents, the store or the stream did before was changed.

- **A proposal saves more:** the options and warnings, the assumptions, the Monitor's evidence (what changed, the verdicts, the switching cost lines), the Planner's reasons and what would change them, the Explainer's paragraphs split into plain text and engine figures, how many tries the number check took, and the currency.
- **A hand-over saves why it stopped:** the reason, the failed step, what is needed (`investment_return`, `conversion_fee`, `event_detail` or `other`, matched by the engine's exact wording), the checkpoint and the steps done. Resume replaces this data.
- **A `cost` event follows every step** (in rupees): the run's total, the day's total and the two caps, so the screen can show them live.
- **The demo model's explanations now carry real engine figures** (built from the Explainer's own templates), so a demo case shows marked figures the way a live one will.
- The scripted stand-in's "bad text" now adds a number to every paragraph, so the number-check failure can be tested on every case.

## Why

Screens 4 to 8 need the data the orchestrator already had at the time of the run; saving it then, from the agents' outcomes, keeps every number the engine's own and lets a page be reopened later without running anything again.

## Honest limits

- Demo-mode data only: the live path has not been run.
- The saved data is built from the agents' outcomes; no new calculation was added.

## How to reproduce

```bash
python3 -m pytest -q
```

## Result

All 1,172 tests pass (8 new: the saved data for each kind of case, figures consistent with the engine, hand-over needs, resume replacing the hand-over, the biggest loans, and the cost events in rupees).
