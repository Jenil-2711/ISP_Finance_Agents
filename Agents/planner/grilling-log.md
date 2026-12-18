# Grilling log: how the Planner's design was decided

The first step of the spec-driven procedure is the "grill": questions asked one by one, each with a suggested answer, until the design is clear. This is the record of that conversation (18 Dec 2026): three questions were put while the Planner was built, and the rest after it was built from the role card, so each answer either confirmed the build or changed it. The agreed words are in [GLOSSARY.md](../../GLOSSARY.md); the spec is in [spec.md](spec.md).

Marks: **Yes** = suggestion accepted. **Corrected** = the person changed the design.

| Q | Topic | Answer |
|---|---|---|
| Q1 | The refinance cases (DC01, DC02, DC06): feed the Planner the engine's offer scan and test all eight demo cases now? | **Corrected.** No: skip them until the Refinance Monitor (4.4) exists. The Planner is tested on DC03, DC04, DC05, DC07 and DC08. |
| Q2 | Which options are refused: "stretched" and "not affordable", or only "not affordable" | Yes: both, and hand over if none is left. |
| Q3 | If the AI picks a valid option that is not the engine's first choice | **Corrected.** The person asked for "whatever is most aligned with the original plan". The plan says the recommendation matches the engine's own ranking, so the engine's first choice is enforced (D-043). |
| P1 | The person's goal: lowest total cost (the default, and it says so), lowest EMI, finish sooner | Yes. |
| P2 | Two options within ₹1,000 on total cost are shown as equal | Yes. |
| P3 | After an income drop: keep every EMI if the engine finds that affordable; otherwise stretch every loan; otherwise hand over | Yes. |
| P4 | "Which loan first" uses the engine's yearly-return ranking and the amount the person names; DC07 puts the 20.45% personal loan first | Yes. |
| P5 | What the borrower sees: the recommendation, up to 5 reasons, what would change it, the other options with the engine's figures, options left out with the reason, any close option, rule flags, the goal used, the assumptions carried from Scenario | Yes. |
| P6 | The Planner's reasons are the AI's words. An independent review showed no check on a sentence is airtight. Which rule? | Yes: **reasons in words only; code shows the figures.** Any digit, number word, fraction or percent sign in a reason is refused, and code prints the engine's figures for the chosen option beside the words. |
| P7 | Out of scope: refinance cases and the verdicts Negotiate and Wait (Monitor), explaining, running the route, saving, the live AI | Yes. |

## What the grilling changed

- The Planner stays at five of eight demo cases until the Refinance Monitor exists (Q1); the accuracy report says so.
- The recommendation is the engine's first choice, enforced in code (Q3, D-043).
- Reasons carry no numbers (P6, D-044). This replaced a figure check that the independent review showed could be got around, and it removes the whole class of "a made-up or wrongly attached figure".
- After the grilling the prototype step produced three versions of the proposal screen (see [prototype/](prototype/)).
