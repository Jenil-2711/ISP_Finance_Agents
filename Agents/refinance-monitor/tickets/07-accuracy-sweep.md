# 07: Accuracy over every loan

**What to build:** a sweep over every open loan, comparing the agent's verdict with an independent check.

**Blocked by:** 03, 04

**Status:** done

- [x] 1,483 loans: Switch 22, Stay 1,183, Wait 278, none differing; the 129 MCLR loans asked for the fee and are marked incomplete
- [x] A sample runs in the normal test suite
- [x] The report states its scope and that Negotiate cannot be shown on this data

## Comments

Done 18 Dec 2026. `python -m loanpilot.agents.refinance_monitor.monitor_eval` (about 40 seconds).
