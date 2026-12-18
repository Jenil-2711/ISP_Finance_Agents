# Look-back: building the Planner (18 Dec 2026)

**What went well**
- The plan's check ("the recommendation matches the engine's own ranking") became a rule the code enforces, so it can be proved on every loan instead of sampled.
- Moving the guards, the number check and the event tap into `agents/common.py` meant the Planner reused exactly what the Scenario agent already had; the Scenario tests did not change.
- A mutation check (breaking each rule on purpose) showed every enforcement rule has a test that fails without it.

**What was awkward**
- First draft of the income-drop tests only ever hit the hand-over branch, because B0007's income choices happened to make every option unaffordable. The mutation and branch check exposed it; the tests now pin one income for each outcome (keep, stretch, hand over) and assert the engine's own status first.
- "The engine's own ranking" meant different things for different events (total cost, the loan-order tool, the keep-or-stretch statuses). Each decision now says which one it uses.
- Three demo cases (DC01, DC02, DC06) depend on the Refinance Monitor, so the "all eight demo cases" check is five of eight until 4.4.

**Decisions made with the project owner (18 Dec)**
- Refinance cases wait for the Monitor; "stretched" and "not affordable" are both refused; on the AI deviating from the engine's ranking, the owner asked for what is most aligned with the original plan, which says the recommendation matches the engine's ranking: so the engine's first choice is enforced (D-043).

**After the grilling and the independent review (18 Dec, later the same day)**
- The review showed that any check on an AI's sentence can be got around (number words, "5k", a real figure attached to the wrong option). Rather than keep patching the checker, the rule became: reasons in words only, and code shows the figures. Nothing numeric can now come from the AI.
- Two real gaps came out of the review: a prepayment bigger than the person's savings could be recommended, and the Planner could walk the route past its own step. Both are fixed and tested.
- The accuracy sweep was partly circular; its report now states its scope and counts the loans it could not check.

**Next:** the Refinance Monitor (4.4), then the Explainer (4.5).
