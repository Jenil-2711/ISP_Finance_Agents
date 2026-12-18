# Look-back: building the Refinance Monitor (18 Dec 2026)

**What went well**
- This time the grilling came first, then the prototype, then the spec and the code. The grilling found, before any code, that Negotiate can never be shown on the demo data and that the role card's "129 MCLR loans" was wrong. Those would have been late surprises.
- Deriving the verdict in code, with the AI only recording it, made "no verdict contradicts the engine" provable on every loan, as for the Planner.
- The shared pieces from the earlier agents (the guards, the event tap, the typed engine errors) were reused unchanged.

**What was awkward**
- A rule I had left as an unfinished phrase ("nearly as much") needed a number, and the review then showed the number was applied to the wrong quantity (before cost, not after). The grilling log now says "after cost".
- My accuracy sweep claimed more than it proved: its difference counter could never fire. The review caught it before it was committed. Reports now say what a sweep cannot catch.
- The same-lender tool answered for loans it does not apply to, so a missing-fee question could be raised for the wrong loan. A guard now refuses it.

**Decisions to confirm**
- D-045 in `project-evolution/decisions.md`, including "saving means after cost" and the 90% threshold (a proposed value, in one place in the engine).
- Negotiate stays a rule that no demo case shows. If you want to see it in the Expo, the dataset would have to change (it is frozen), or a case would have to be built from made-up engine results and labelled so.

**Next:** the Explainer (4.5), grilling first. It has no tools and must use only the engine's exact figures.
