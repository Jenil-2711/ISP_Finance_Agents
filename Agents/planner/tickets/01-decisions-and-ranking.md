# 01: Decisions and the engine's ranking

**What to build:** turn what the Scenario agent priced (and the loan-order tool) into decisions, and rank each under the person's goal in code.

**Blocked by:** none

**Status:** done

- [x] Only real choices are decisions; the standard scenario rows are not
- [x] Lowest total cost (default), lowest EMI, finish sooner; flagged options left out and listed
- [x] Options within ₹1,000 on total cost are close (exactly ₹1,000 counts)
- [x] Loan order and income-drop keep-or-stretch use the engine's own order

## Comments

Done 18 Dec 2026. `src/loanpilot/agents/planner/ranking.py`; `tests/agents/planner/test_ranking.py`.
