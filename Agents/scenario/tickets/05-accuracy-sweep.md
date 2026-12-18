# 05: Accuracy over every loan

**What to build:** a sweep that runs the agent (scripted) on every open loan and compares the table with the engine's.

**Blocked by:** 02

**Status:** done

- [x] 1,483 loans, 11,188 options, none lost or changed; report written to `reports/accuracy-report.md`
- [x] A sample (8 demo cases and about 60 loans) runs in the normal test suite

## Comments

Done 18 Dec 2026. `python -m loanpilot.agents.scenario.scenario_eval` (about 70 seconds).
