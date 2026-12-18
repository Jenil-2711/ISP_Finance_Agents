# Grilling log: how the Refinance Monitor's design was decided

The first step of the spec-driven procedure is the "grill": questions asked one by one, each with a suggested answer, until the design is clear. This is the record of that conversation (18 Dec 2026), held **before** any code was written, as the Document Reader's was. The agreed words are in [GLOSSARY.md](../../GLOSSARY.md); the spec is in [spec.md](spec.md).

Marks: **Yes** = suggestion accepted. **Corrected** = the person changed the design.

| Q | Topic | Answer |
|---|---|---|
| M1 | What starts it: a benchmark (rate) change, an income change or bonus, a new offer, or the borrower asking "should I switch?", one case at a time (the batch run over all borrowers, plan 7.9, reuses it) | Yes. |
| M2 | Who decides Switch, Stay, Negotiate or Wait | Yes: **code decides from the engine's own checks** (the margin check, the lock-in, the same-lender check). The AI chooses tools; it cannot record a different verdict. Same pattern as the Planner (D-043). |
| M3 | Negotiate versus Switch: skill 36 says "nearly as much", without a number | Yes: Negotiate if asking the current lender passes the margin check **and saves at least 90% of the best transfer's saving**; otherwise Switch, with a note to ask the current lender to match first. A proposed value, written down and changeable. *Clarified after the independent review: "saving" means the saving after each option's own cost, the way the engine ranks transfers.* |
| M4 | DC06 (the teaser is cheapest on total cost, yet no switch passes the margin check) | Yes: **Stay**, naming the teaser: it is cheapest on total cost, flagged as a teaser, its fee shown, its discount rests on the teaser's terms, and the margin check fails. The person decides. |
| M5 | Wait versus Stay | Yes: **Wait only for a lock-in** (it names the date the lock-in ends). Stay for everything else: too little time left, no lower-rate offer passing, no saving. |
| M6 | An MCLR loan's Negotiate check needs the lender's conversion fee, which only the person knows | Yes: **ask for it, and still show the transfer verdict meanwhile, marked incomplete** until the fee is given. Nothing is assumed, not even zero (ADR 0001). |
| M7 | Words: no AI sentence or number in the outcome (D-044) | Yes: the "what changed" note and the reasons are the engine's own texts, assembled by code. The AI only chooses tools. |
| M8 | Out of scope: applying for or moving a loan, choosing among the Planner's options, explaining (Explainer), the batch run, real lender data, the live AI; every Switch is shown as an estimate to confirm with the bank | Yes. |

## What the grilling found in the data (before the build)

- **Negotiate cannot be produced from dataset v1.** For all 129 open MCLR loans, repricing to the lender's repo-linked rate never passes the margin check, even with a fee of zero. The code supports Negotiate and its tests use stubbed engine results; no demo case will show it.
- Only 22 of 1,483 open loans have a transfer that passes the checks.
- The role card said "a rate change that affects 129 MCLR loans". 129 is the total of open MCLR loans; no single change affects that many (the 4 Dec repo move touches 379 repo-linked loans; the largest MCLR change touches 19). The role card was corrected.

## What the grilling changed

- The verdict is derived by code and enforced, not chosen by the AI (M2), like the Planner's choice.
- The outcome contains no AI words (M7); the Explainer (4.5) turns it into plain language.
- The role card's test list and the "129 MCLR loans" line were corrected.
