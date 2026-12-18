# Review of the Scenario agent (18 December 2026)

A separate Claude agent that had not seen the code being written reviewed the Scenario agent and ran each finding against the real code (probe scripts, not opinions). All findings that were real are fixed, each with tests (851 tests now pass across the repository; 51 for this agent).

| # | Severity | Finding | Fix |
|---|---|---|---|
| 1 | High | Every argument of every successful tool call counted as an "engine figure", so the AI could pass numbers of its own to `solve_tenure_for_emi` and then quote them in its note | Removed the AI's note altogether (design decision S5): the outcome holds only what code built from the engine's results. The figure check was removed from this agent |
| 2 | Medium-high | `replan_rate_change.target_months` was chosen by the AI and went straight into the options table | Refused: the end date to aim for is the loan's own; the AI must leave it out |
| 3 | Medium | The person's own what-if was never checked as priced, so "stops and asks" depended on the AI calling the right tool (a bonus with no investment return came out "ready") | Code now checks that every amount, new income, fixed rate and custom change the person gave was priced or refused with a reason, else it hands over; a bonus without the return stops and asks even if the AI never tried the comparison |
| 4 | Medium | The hand-over was decided by finding the words "hand over" in an error, which can include text the AI chose, and it discarded options already priced | The engine now raises a typed `MustHandOver`; the tool layer passes it on as `ToolHandOver`; agents read the type, never the words |
| 5 | Low-medium | A loan whose EMI the rules require to be raised (`must_raise`) showed no sign of it | Shown as a warning in the outcome |
| 6 | Low-medium | A name could leak into the hand-over because `known` had to be passed twice | The runtime's own `known` is the default |
| 7 | Low | The number check wrongly removed valid notes ("61 EMIs") and let odd forms through ("3 1 3 6 1", zero-width characters) | No longer applies: there is no note. The Planner's rule is stricter (see its review) |
| 8 | Low | The role card promised "affordability" but a prepayment option had none; two hand-over tests only matched a string they raised themselves; the privacy test asserted nothing about personal data; the accuracy sweep compared the agent with the same service calls | A prepayment bigger than the borrower's savings is now marked "not affordable" by the engine; the hand-over tests use real engine failures (an EMI too low on a fixed-rate loan); a test proves a name never reaches the model, the hand-over or the checkpoint; the accuracy report states plainly that it checks the table, not the engine |
| extra | Info | The prepay-or-invest comparison is not a row of the options table | Exposed as `comparisons`, exactly as the engine gave it |

Not changed, by design: the role card's "Output" lists affordability, which the engine judges only where it has an EMI to judge; prepayment options now carry the engine's cash check, other options carry none.
