# 05: Confirmation flow

**What to build:** The borrower can confirm, edit or fill in each field. After every edit the engine's checks run again. The record can be confirmed only when every field is settled and valid; cancelling discards the loan. Changed fields are recorded with the reason.

**Blocked by:** 03, 04

**Status:** done

- [x] Confirm is refused while any field is missing, uncertain and unchecked, or invalid
- [x] Editing a field re-runs the checks and updates the status to entered by you
- [x] Cancel leaves nothing saved
- [x] Every change is recorded with its reason
- [x] A confirmed record is marked confirmed with the time

## Comments

Done 15 Dec 2026. `src/loanpilot/agents/document_reader/confirmation.py`: needs_you / settled / confirmed / cancelled; edit, check, cancel, confirm; engine checks re-run after every change; every change recorded. 7 new tests in `tests/agents/document_reader/test_reader.py`.
