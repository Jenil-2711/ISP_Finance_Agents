# Look-back: building the Explainer (18 Dec 2026)

**What went well**
- The grilling came first and settled the hard question before any code: the Explainer is the one agent whose job is to write, so the earlier rule "no AI figure" needed a new form. Slots (the AI writes the sentence, code fills the figure) kept the rule and kept the text natural.
- The smoke test on real outcomes found a design flaw in minutes: a real figure under the wrong option's name. Two guards followed before the review saw it.
- The shared pieces (the guards, `numbers_in`, the typed errors, `money.inr`) were reused or moved to one place, and the Planner and Monitor gained from the stricter versions.

**What was awkward**
- **My own sweep missed a High defect**: it built the Planner's outcome by hand, so it never carried a rule note, and 20 loans (including DC08) could not be explained. The reviewer found it by running the real Planner path. A sweep must be built from the real path, and the new one is.
- **My grilling log overclaimed**: it said slots remove the whole class of "wrong or wrongly attached figure". They remove made-up figures; a true figure with a false word beside it ("old", "higher") cannot be checked by code. The claim is corrected everywhere, and the sentence rules do what code can.
- Mutation checking again found tests that could never fail (the second number check, text normalisation); each now has a test that does.

**Decisions to confirm**
- D-046. Note one choice made while building: the Monitor's own texts now use the same money format, which changed three of its tests' expected strings (₹15,000 for ₹15000.00).
- Everyday words such as "one", "half" and "double" are refused, because they are number words. The AI rewrites; the alternative would be a weaker check.

**Next:** with the five agents built, the next step on the plan is **L5, the orchestrator**: run Monitor, Scenario, Planner and Explainer as one case along the agent-chosen route, run the number-check step on the Explainer's result, save the proposal, and ask for approval. It is the first piece that wires the agents together, so it needs a grilling of its own.
