# 03: Stop and ask, record failures, hand over

**What to build:** the stops from the role card, enforced by code.

**Blocked by:** 02

**Status:** done

- [x] DC04 bonus without a return: `needs_information`, lists exactly what is needed, nothing assumed, even if the AI forgets to ask
- [x] A scenario that fails (prepayment inside the lock-in) is recorded in `failed`; the rest carry on
- [x] Base case fails, EMI too low to repay (negative amortisation): hand-over with a checkpoint
- [x] Cost cap reached, or nothing priced: hand-over

## Comments

Done 18 Dec 2026. `NeedsInformation` added to `tools.py`; the runtime event carries `needs`.
