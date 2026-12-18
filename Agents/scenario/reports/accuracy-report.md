# Scenario agent: accuracy report

Measured with a scripted stand-in for the AI (the live AI is not connected yet), so this tests the code around the model:
no option may be lost, changed or invented between the engine and the table the agent hands on.

- Open loans checked: **1483** (every loan with a balance in dataset v1)
- Options the engine priced: **11188**; options in the agent's tables: **11188**
- Tables that differ from the engine's in any EMI, months, end date or total interest: **0**
- Loans the engine refuses to price (the agent would hand over): **0**
- Result: **every option equals the engine's**

Scope, honestly: the expected figures come from the same engine calls the agent makes, so this proves that no option is lost, changed or invented on the way into the table (the tool layer and the table builder), not that the engine's maths is right; the engine has its own tests. The custom what-ifs, the guards and the stops are covered by the unit tests, not by this sweep.


Rebuild: `python -m loanpilot.agents.scenario.scenario_eval`.
