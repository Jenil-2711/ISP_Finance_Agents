# 01: The verdict from the engine's checks

**What to build:** pure code that turns the engine's results for one loan into Switch, Stay, Negotiate or Wait, with the engine's own words.

**Blocked by:** none

**Status:** done

- [x] Wait only for a lock-in still running (the date is named); a lock-in that has ended does not block
- [x] Negotiate if asking the current lender passes the margin check and saves at least 90% of the best transfer's saving (the rule is in the engine: `prefer_same_lender`); Switch if a transfer passes; else Stay
- [x] A missing fee marks the answer incomplete and lists the need; a teaser is named with its fee and the warning

## Comments

Done 18 Dec 2026. `src/loanpilot/agents/refinance_monitor/verdict.py`, `engine/refinance.py`; `test_verdict.py`.
