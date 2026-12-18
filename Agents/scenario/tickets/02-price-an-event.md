# 02: Price an event and build the options table

**What to build:** run an event (rate rise, income drop, bonus) on the fake client and return the priced options side by side, built by code from the tool results, with the assumption each rests on.

**Blocked by:** 01

**Status:** done

- [x] DC05 rate rise: every option equals the engine's (`replan_rate_change`, `run_standard_scenarios`)
- [x] DC04 bonus, return given: prepayment options with the charge, and the comparison with the person's return shown
- [x] Income drop: the stretch options per loan and the affordability before and after
- [x] The agent never says which option is best

## Comments

Done 18 Dec 2026. `_options_in` recognises the engine's option and scenario-row shapes.
