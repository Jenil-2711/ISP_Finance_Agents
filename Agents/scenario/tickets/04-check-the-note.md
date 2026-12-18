# 04: Check the agent's note

**What to build:** the agent's short note is kept only if every number in it is an engine figure (or one the person gave).

**Blocked by:** 02

**Status:** done, then removed (grilling S5: no AI note at all; see ticket 07)

- [x] A note with exact engine figures is kept
- [x] A made-up number, a rounded number, or a note that is too long removes the note; the options stay

## Comments

Done 18 Dec 2026. Uses the existing number checker (`guards.verify_numbers`).
