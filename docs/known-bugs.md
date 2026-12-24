# Known bugs and gaps, ranked

For the release candidate (`rc1`). Written 20 December 2026, updated 23 December 2026. Severity follows the [master plan](plan.md) section 9:

- **Severity 1:** a wrong number, a crash in a demo case, a privacy leak, or a recommendation without approval. Blocks the release.
- **Severity 2:** a demo case works, but the explanation or a screen is wrong. Must be fixed by 20:00 on 23 Dec.
- **Severity 3:** cosmetic, or a gap in testing or tooling. Fixed if time allows; otherwise stated as a known limitation.

## Severity 1

None open. Three were found and fixed on 23 Dec ([security review](reviews/security-review.md), [news engine review](reviews/news-search-engine-review.md)): personal data unmasked in some event fields, "Rs 55 lakh" read as ₹55, and wrong or doubled news moves.

Checked on 23 Dec:
- The full test suite: 1,661 pass, 0 fail.
- The eight demo cases, re-run against their stored records.
- The batch run over all 1,483 loans: 0 crashes (20 Dec).
- Every explanation figure equals the engine's (21,302 figures, 20 Dec).
- Privacy masking, tested on what the AI receives.
- The secret scan: clean.

## Severity 2

None open.

| # | Bug | Status |
|---|---|---|
| 1 | **The SBI news was applied on top of the RBI move**: LN00002, LN00004, LN00005 and LN00007 got two news cases each, LN00001 two banners | **Fixed 20 Dec** (D-065): a bank move of the same size within 15 days of a repo move is a follow-up, found by code. Replay now gives one case and one banner per loan |
| 6 | **Demo case 1's explanation ran off a phone screen** on the 3D website: a long engine figure did not wrap. Found in Firefox | **Fixed 23 Dec** |
| 8 | **"The agent did not finish within 8 steps"** on a switch-or-stay check, seen live on B0005 (24 Dec): the offer comparison takes the contract's months left (119), but the AI was shown only 162 and 171. 496 of the 1,483 loans have such a difference | **Fixed 24 Dec**: the request and every refusal give the exact values to use |
| 9 | **"Can't reach the LoanPilot server" while a trace was open** (24 Dec): the health check asked the distant database a dozen questions in a row (1.5 to 2.7 s when idle, over 5 s with several traces open in a simulation), which can make the host restart the server; a restart also cuts off the running case | **Fixed 24 Dec**: health answers in about a second at most, and a trace asks the database less often when it is slow. The restart cause is inferred from timings, not read from Render's log |
| 10 | **The Monitor said "No benchmark changed"** in a rate-change case (demo case 5 too): it looked from the day after the change. The options and figures were right | **Fixed 24 Dec** (D-087) |

## Severity 3

| # | Bug or gap | Where | Effect | Fix |
|---|---|---|---|---|
| 2 | A scanned-letter test fails when the optional OCR engine isn't installed, instead of being skipped | `tests/agents/document_reader/test_reader.py` (`test_a_scanned_pdf_with_nothing_to_read_hands_over_asking_for_a_clearer_scan`) | One red test on a fresh install without `.[ocr]` | **Fixed 20 Dec**: skipped when RapidOCR is missing, like the other OCR tests |
| 3 | The screen browser check stops at the scan step when the OCR engine isn't installed | `scripts/check_screens.js` | The checks after that step don't run | Skip the scan steps when `/api/health` or the reader says OCR is missing |
| 4 | Recorded-run mode (the app replays a saved run with no internet) is not built | plan section 10 | Offline, the app runs on the demo model instead. The figures are the same, but it isn't a replay of a live run | **Decided 23 Dec** (D-074): not built; the demo model and the recorded news are the offline fallback |
| 7 | The Explanation and Approval pages said the result "appears here when ready", but a page opened while the agents work does not refresh by itself | both websites | A person could wait on a still page | **Fixed 23 Dec**: the page now says to watch the trace and open it again |
| 5 | An intermittent failure in a concurrency test, seen once and never reproduced (210 runs) | `tests/workflow/` | None seen since | Taken off the to-do list (D-063) |

## Not yet run (risks, not bugs)

| What | Why it matters |
|---|---|
| The news engine's stricter rules (D-075) on the live sites | Tested offline only; the first check after the update saves new page baselines |
| The 8 demo cases and the Document Reader accuracy on the live AI (Gemini) | Every accuracy figure was measured with a scripted stand-in for the AI |
| The Claude path (`LOANPILOT_PROVIDER=anthropic`) | Never run: there is no paid key |
| Gemini's free limit | The news check and the cases share 500 requests a day |

## Limitations to state (not bugs)

- A Negotiate verdict can't be shown on dataset v1: no MCLR loan's repricing passes the margin check. The rule is tested on made-up engine results.
- Security limits (names in free text, shared demo cases, no limit per person on cases): see the [security review](reviews/security-review.md).
- Synthetic loans and lenders. GST at 18% rests on secondary sources. The NBFC layers are our proposal. Dates are limited to days 1 to 28.
- The hosted website cannot read photos or scanned PDFs (no OCR engine on the free plan). A loan added from a letter cannot yet be edited or removed (D-085).
- Scanned letters were measured on pictures made in code. Handwriting is not read.
- See [plan.md section 11](plan.md) and the [Q&A sheet](Planning/qa-sheet.md).
