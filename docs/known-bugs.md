# Known bugs and gaps, ranked

For the release candidate (`rc1`). Written 20 December 2026. Severity follows the [master plan](plan.md) section 9:

- **Severity 1:** a wrong number, a crash in a demo case, a privacy leak, or a recommendation without approval. Blocks the release.
- **Severity 2:** a demo case works, but the explanation or a screen is wrong. Must be fixed by 20:00 on 23 Dec.
- **Severity 3:** cosmetic, or a gap in testing or tooling. Fixed if time allows; otherwise stated as a known limitation.

## Severity 1

None known. Checked on 20 Dec:
- The full test suite: 1,359 pass, 12 skipped (the OCR tests skip when the OCR engine isn't installed).
- The eight demo cases, re-run against their stored records.
- The batch run over all 1,483 loans: 0 crashes.
- Every explanation figure equals the engine's (21,302 figures).
- Privacy masking, tested on what the AI receives.
- The secret scan: clean.

## Severity 2

None open.

| # | Bug | Status |
|---|---|---|
| 1 | **The SBI news was applied on top of the RBI move**: LN00002, LN00004, LN00005 and LN00007 got two news cases each, LN00001 two banners | **Fixed 20 Dec** (D-065): a bank move of the same size within 15 days of a repo move is a follow-up, found by code. Replay now gives one case and one banner per loan |

## Severity 3

| # | Bug or gap | Where | Effect | Fix |
|---|---|---|---|---|
| 2 | A scanned-letter test fails when the optional OCR engine isn't installed, instead of being skipped | `tests/agents/document_reader/test_reader.py` (`test_a_scanned_pdf_with_nothing_to_read_hands_over_asking_for_a_clearer_scan`) | One red test on a fresh install without `.[ocr]` | **Fixed 20 Dec**: skipped when RapidOCR is missing, like the other OCR tests |
| 3 | The screen browser check stops at the scan step when the OCR engine isn't installed | `scripts/check_screens.js` | The checks after that step don't run | Skip the scan steps when `/api/health` or the reader says OCR is missing |
| 4 | Recorded-run mode (the app replays a saved run with no internet) is not built | plan section 10 | Offline, the app runs on the demo model instead. The figures are the same, but it isn't a replay of a live run | Not built, by the owner's choice: the demo model and the recorded news are the offline fallback (D-066) |
| 5 | An intermittent failure in a concurrency test, seen once and never reproduced (210 runs) | `tests/workflow/` | None seen since | Taken off the to-do list (D-063) |

## Not yet run (risks, not bugs)

| What | Why it matters |
|---|---|
| The news search engine against the live sites | Some sites may block automated reading or change their pages; only the recorded news has been tested |
| The 8 demo cases and the Document Reader accuracy on the live AI (Gemini) | Every accuracy figure was measured with a scripted stand-in for the AI |
| The Claude path (`LOANPILOT_PROVIDER=anthropic`) | Never run: there is no paid key |
| Gemini's free limit | The news check and the cases share 500 requests a day |

## Limitations to state (not bugs)

- A Negotiate verdict can't be shown on dataset v1: no MCLR loan's repricing passes the margin check. The rule is tested on made-up engine results.
- Synthetic loans and lenders. GST at 18% rests on secondary sources. The NBFC layers are our proposal. Dates are limited to days 1 to 28.
- Scanned letters were measured on pictures made in code. Handwriting is not read.
- See [plan.md section 11](plan.md) and the [Q&A sheet](Planning/qa-sheet.md).
