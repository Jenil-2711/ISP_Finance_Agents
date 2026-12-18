# 05: Accuracy over every loan

**What to build:** a sweep: for every open loan, a scripted model tries to recommend each option in turn; only the engine's first choice may be accepted.

**Blocked by:** 02

**Status:** done

- [x] 1,483 loans, 2,688 decisions, 8,042 options tried, 2,626 accepted, 62 all-flagged (hand-over), 0 problems
- [x] A sample runs in the normal test suite
- [x] DC01, DC02 and DC06 are listed as waiting for the Refinance Monitor (4.4)

## Comments

Done 18 Dec 2026. `python -m loanpilot.agents.planner.planner_eval` (about 25 seconds).
