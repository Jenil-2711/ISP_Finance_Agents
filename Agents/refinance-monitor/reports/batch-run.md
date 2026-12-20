# Refinance Monitor: batch run over every borrower (plan item 7.9)

Every open loan of every borrower in dataset v1 went through the whole app as a "Should I switch lenders?" case: the orchestrator, the Refinance Monitor, the Explainer, the number check and the SQLite store, on the labelled demo model (no AI called, nothing paid).

- Borrowers with an open loan: **1000** of **1000**; open loans run: **1483**
- How the cases ended: **handed over** 129, **waiting for approval** 1354
- Verdicts shown for approval: **Stay** 1054, **Switch** 22, **Wait** 278
- Hand-overs, by what the person must give: the fee your lender charges to move this loan to repo-linked pricing: **129**
- Crashes, unexpected problems, unexplained Switch verdicts or alerts: **0**
- Runtime: **94.0 s** in all; per case median **44 ms**, 95th percentile **163 ms**, slowest **766 ms**
- Result: **clean: no crash, no unexplained alert**

What counts as explained: a case waiting for approval has every number verified, a written explanation, one verdict for its loan with reasons and the estimate note, and a Switch also names its offer, its break-even month and a passed margin check from the engine. A hand-over states its reason and what the person must give.

Scope, honestly: the demo model records the verdict the independent check gives, so this proves the app's whole path holds on every loan, not the AI's judgement; the verdicts are checked by `monitor_eval` (see accuracy-report.md), and the live AI is not measured here. The runtime is for the demo model on this machine: a live AI adds its own time to every step.


Rebuild: `python -m loanpilot.agents.refinance_monitor.batch_run`.
