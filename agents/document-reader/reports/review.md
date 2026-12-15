# Review of the Document Reader (15 December 2026)

A separate Claude agent that had not seen the code being written reviewed the Document Reader and ran each finding against the real code. All findings that were real are fixed, each with tests (474 tests now pass).

| # | Severity | Finding | Fix |
|---|---|---|---|
| 1 | High | Confirm accepted an amount of `NaN` or `Infinity`, and a failed edit left the old "settled" state, so such a record could be confirmed | The engine's checks reject non-finite numbers. A failed edit restores the old value. Confirm re-checks the whole record at the moment of confirming |
| 2 | High | A letter whose text held HTML (for example in the lender name) was shown as live HTML on the page | Every value is escaped; verified in a real browser that no script runs |
| 3 | Medium | A value marked found only needed its citation to be somewhere in the letter, so an unrelated sentence could "prove" a zero (against ADR 0001) | The citation must also show the value: the number, the date, the word, or a "no charge" phrase for zero |
| 4 | Medium | The processing fee was never checked | Added to the engine's loan checks |
| 5 | Medium | Cancel worked after confirm; illegal actions returned a server error | Cancel after confirm is refused; illegal actions return 409 or 422 |
| 6 | Medium | Names were hidden only from `Borrower:`, `Name:` and `Dear` lines, and only as a full name | Co-applicants and guarantors are found, each part of a name is hidden, and lender names are not mistaken for people |
| 7 | Medium-low | After an edit, the "what I need" text still showed the first draft | It now follows the borrower's current answers |
| 8 | Low | Highlighting could corrupt the page when a citation matched markup | The letter is highlighted by position, and every piece is escaped |
| 9 | Low | A failed upload left the previous loan's Confirm button live | A failed upload clears the screen and the file box |
| 10 | Low | Some tests could never fail; the accuracy check measures the scripted reader | New tests cover each finding above. The accuracy report says plainly that the scripted reader cannot hallucinate; the live AI still has to be measured |
| extra | Info | The daily cost cap was reset on every read | The day's spending now carries across reads |

Not fixed, by design: names the masker cannot find by label (a name only in the body of a letter with no header) can still reach the model. The honest limit is stated in the glossary of risks for the Expo.
