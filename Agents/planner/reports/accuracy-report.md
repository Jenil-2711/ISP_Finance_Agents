# Planner: accuracy report

Measured with a scripted stand-in for the AI (the live AI is not connected yet), so this tests the code around the model: a recommendation must name a priced option, and must be the engine's own first choice.

- Open loans checked: **1483**; decisions checked (rate-change options, and the options after prepaying a tenth of the balance where the rules allow it): **2688**
- Options a scripted model tried to recommend, one at a time: **8042**; accepted: **2626** (one per decision at most: only the engine's first choice among the options it does not flag)
- Decisions where the engine flags every option, so nothing may be recommended and the Planner hands over to a person: **62**
- Not checked, because the engine itself refuses to price them: rate-change **0**, prepayment **278** loans (a prepayment inside its lock-in)
- Decisions where the accepted option was not the oracle's pick, or a flagged option was accepted: **0**
- Result: **the Planner can only recommend the engine's first choice, on every loan the engine prices**

Scope, honestly: the oracle uses the plan's own definition of cost (interest plus charges, among options the engine does not flag), the same as the Planner, so this proves the wiring and the enforcement, not that the definition is the right one. The AI's reasons, the income and loan-order paths and the route are covered by the unit tests, not by this sweep.

## The demo cases

| Case | The engine's first choice (what the Planner may recommend) |
|---|---|
| DC03 | prepay, keep the EMI, finish sooner |
| DC04 | prepay, keep the EMI, finish sooner |
| DC05 | keep the end date, raise the EMI |
| DC07 | put the money into LN00009 (personal loan) |
| DC08 | prepay, keep the EMI, finish sooner |
| DC01, DC02, DC06 | Refinance cases: they wait for the Refinance Monitor (plan item 4.4) |


Rebuild: `python -m loanpilot.agents.planner.planner_eval`.
