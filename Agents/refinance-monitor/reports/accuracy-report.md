# Refinance Monitor: accuracy report

Measured with a scripted stand-in for the AI (the live AI is not connected yet), so this tests the code around the model: the tools, the guards, the evidence rules and the derivation of the verdict.

- Open loans checked: **1483** (every loan with a balance in dataset v1)
- Verdicts: **Stay** 1183, **Switch** 22, **Wait** 278; **Negotiate** 0 (see below)
- Verdicts that differ from the independent check (the loan's own lock-in state and the engine's offer scan): **0**; loans where the engine's checks refused the independent verdict, or the run could not finish: **0**
- MCLR loans, where the person's conversion fee is needed: **129** asked for it, and their verdict is marked incomplete (**129**)
- Result: **every verdict equals the independent check**

Scope, honestly: the independent check takes the lock-in from the loan's own state but shares the engine's offer scan with the agent, and its logic is the same three rules as the derivation, so a wrong derivation that matched them could not be caught here: the unit tests check each rule against made-up engine results. This sweep proves the evidence rules, the guards and the wiring on every loan, not that the engine's break-even maths is right (the engine has its own tests). The AI's tool choices, the rate-change and bonus events, the hand-overs and the Negotiate rule are covered by the unit tests, not by this sweep.

## The demo cases

| Case | Verdict | The engine's reason |
|---|---|---|
| DC01 | Switch | Break-even in month 15, 226 months before the loan ends. (OF0211 is a teaser offer at 8.35%: the cheapest on total cos...) |
| DC02 | Stay | Only 11 months left; refinancing rarely pays this late.  |
| DC06 | Stay | No lower-rate offer passes the break-even check. (OF0211 is a teaser offer at 8.45%: the cheapest on total cos...) |

## Negotiate

On dataset v1 no loan gives Negotiate: for all 129 open MCLR loans, asking the current lender to reprice never passes the margin check, even with a fee of zero. The rule (at least 90% of the best transfer's saving, from the engine) is tested on made-up engine results. No demo case will show it.


Rebuild: `python -m loanpilot.agents.refinance_monitor.monitor_eval`.
