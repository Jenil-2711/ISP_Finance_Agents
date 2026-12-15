# 05: Confirmation flow

**What to build:** The borrower can confirm, edit or fill in each field. After every edit the engine's checks run again. The record can be confirmed only when every field is settled and valid; cancelling discards the loan. Changed fields are recorded with the reason.

**Blocked by:** 03, 04

**Status:** ready-for-agent

- [ ] Confirm is refused while any field is missing, uncertain and unchecked, or invalid
- [ ] Editing a field re-runs the checks and updates the status to entered by you
- [ ] Cancel leaves nothing saved
- [ ] Every change is recorded with its reason
- [ ] A confirmed record is marked confirmed with the time
