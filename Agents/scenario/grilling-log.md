# Grilling log: how the Scenario agent's design was decided

The first step of the spec-driven procedure is the "grill": questions asked one by one, each with a suggested answer, until the design is clear. This is the record of that conversation (18 Dec 2026), held after the first version was built from the role card, so each answer either confirmed the build or changed it. The agreed words are in [GLOSSARY.md](../../GLOSSARY.md); the spec is in [spec.md](spec.md).

Marks: **Yes** = suggestion accepted. **Corrected** = the person changed the design.

| Q | Topic | Answer |
|---|---|---|
| S1 | Which events start the Scenario agent: a rate change, an income change, a bonus and a "what if" question (not a new offer or an uploaded letter) | Yes. |
| S2 | The standard "what if" set on a floating loan: benchmark +0.50, +0.25, -0.25, -0.50 points, income -20%, EMI +10% (still marked "proposed") | Yes: keep it and mark it decided. This closes the open decision on skill 29. |
| S3 | What the borrower sees: a table, one row per option, with EMI, months left, end date, total interest, affordability, the change from the base case, the assumption each rests on, and any failed scenario with its reason | Yes. |
| S4 | The person's own what-ifs: only a bonus or prepayment amount, a new income, a fixed rate and the investment return | **Corrected.** The person must also be able to name a custom EMI change or rate move. |
| S4b | In what forms | **All four:** EMI in rupees more or less; EMI as a percentage; a benchmark move in points from a date; income as a percentage. |
| S4c | Anything else for version 1 | Yes: only those four for now. Anything else is a later idea. |
| S5 | After the tools run, the AI writes a short note, number-checked | **Corrected.** No AI note at all. The agent returns only the table, the failures and the assumptions, all built by code. |
| S6 | Stops: a failed base case, an EMI too low to repay the loan, or the cost cap hand over; one failed scenario is shown with its reason and the rest carry on; a missing value stops and asks | Yes. |
| S7 | Out of scope: choosing or recommending (Planner), explaining (Explainer), deciding when it runs (orchestrator), saving, the live AI | Yes. |

## What the grilling changed

- Added `run_custom_scenario`, a 26th tool, and `WhatIf` in the request: the person's own change in four forms, priced beside the base case. The engine's `Scenario` gained an EMI change in rupees. Every number in a custom what-if must be the person's; the agent may not try numbers of its own.
- Removed the AI's note (S5). The outcome has no text from the AI; this also removed the number-check weaknesses the independent review found in it (see [reports/review.md](reports/review.md)).
- The standard set is now a decided default, not a proposal (S2).
- Because everything the person names must be priced, the agent now hands over if something they gave was neither priced nor refused with a reason.
- After the grilling the prototype step produced three screen versions of the comparison (see [prototype/](prototype/)).
