# 02: The tools and the guards

**What to build:** the registry the agent runs with: exactly the role-card tools, each checked against the request.

**Blocked by:** none

**Status:** done

- [x] Only the card's tools; another borrower's loan is refused
- [x] `since` must be the request's date; the loan figures for `compare_loan_offers` come from the data (a balance transfer); the alert saving must be one the scan returned
- [x] The conversion fee is not a tool input

## Comments

Done 18 Dec 2026. `monitor_registry` in `monitor.py`.
