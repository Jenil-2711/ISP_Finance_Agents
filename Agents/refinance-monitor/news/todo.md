# News capability for the Refinance Monitor: to-do list

Work still to do for the news capability. Kept apart from the main summary
(`summary.md`). Shown only when the project owner asks for it.

Taken from the final summary of 19 Dec 2026, recorded 20 Dec 2026.

## Decide

1. **Absolute vs change**: does the agent accept a change ("up 0.25%"), an
   absolute rate ("now starts at 7.50%"), or both?
2. **Double counting**: how to stop a repo hike and a bank's follow-up
   articles about it being applied twice to floating loans.
3. **News number → offer**: design how the engine applies a market move to
   the offers in the frozen rate table.
4. **Source priority**: the team confirms the reading of section 5 (Tier 1
   outranks Tier 2; a newspaper-only number is accepted, marked lower
   priority).

## Check

5. SBI education rate page: check whether a `sbi.bank.in` copy exists.
6. The repo's benchmark file lists 6.00% from 4 Dec 2026. The RBI decision
   for that date is not verified: check it before using it in a demo.

## Build and connect

7. Connect the live AI: gates G0 and G2 to G5 are not passed yet, and the
   news agent depends on them.
8. Add a new demo case (DC09) and a news step in the Expo script
   (suggested).

## Test

9. Left to the team; try as much as possible:
   - the saved real articles
   - a planted article with hidden instructions
   - a failing source
   - a repeated article
   - an article with no number
