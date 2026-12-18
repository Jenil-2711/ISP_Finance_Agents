# Look-back: building the Scenario agent (18 Dec 2026)

**What went well**
- The role card was already a good spec: its "Never" and "Stops" lines became tests almost one to one.
- Building the options table in code, not asking the AI to report it, made "every figure equals the engine's" true by construction and easy to prove over all 1,483 loans.
- The missing-value rule (ADR 0001) is now enforced where code can see it, not only in the prompt.

**What was awkward**
- The runtime turned "I need the investment return" into plain text, so code could not tell a polite refusal from any other failure. We added a typed `NeedsInformation`; the Refinance Monitor needs it too (the repricing fee).
- A fresh container did not have the project installed; the first test run failed at import until `pip install -e ".[dev,web,mcp]"`. The repo map test was already failing on a new image file.

**Decisions to confirm**
- D-042 in `project-evolution/decisions.md`.
- Default model for the run is `MODEL_STRONG`; the choice should be revisited when real prices are entered (plan 0.6).

**After the grilling and the independent review (18 Dec, later the same day)**
- The grilling was done after the build, not before. Two answers changed the design (the person's own what-ifs, and no AI note) and the review found a real hole in the note's number check. Doing the grilling first, as for the Document Reader, would have saved that rework.
- The review found that "stops and asks even if the AI forgets" was only true if the AI had tried the call. Code now checks that everything the person gave was priced, refused or handed over.
- Matching the words "hand over" in an error was wrong in two directions; the engine now raises a typed error.
- A "mutation check" (breaking each rule on purpose) caught one test that could never fail; it was strengthened.

**Next:** the Refinance Monitor (4.4).
