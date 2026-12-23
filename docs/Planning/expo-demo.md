# Expo demo

The Expo is on **Thursday 24 December 2026**. This is the outline, the kit and the backup plan, from [plan.md](../plan.md) section 10. Everything in it is built. The minute-by-minute script with the clicks is [demo-script.md](demo-script.md), the answers are in [qa-sheet.md](qa-sheet.md), and the slides and printable one-pager are in [presentation/](../../presentation/README.md).

## Demo script (8 minutes, rehearsed three times)

1. **The problem**, in 30 seconds, with the one number from the presentation.
2. **Pick a borrower**; show the loan and the real rate story (repo plus spread).
3. **Event simulator:** a repo rate rise. Watch the agents work in the live trace; show the options; show the explanation with the verified numbers; **approve**.
4. **DC01 versus DC02:** one switch that pays, one that does not.
5. **Upload a PDF sanction letter**: show extraction and the confirm step; show a planted hidden instruction being stopped.
6. **DC07 or DC08** as the closing case (rules in action).
   - Or the **news search engine**: replay the recorded RBI and SBI news (live if the network allows), show the banner on the portfolio, open the case; with the planted article, show the hidden instruction being stopped (D-062).
7. **The safety slide:** the AI reasons, code enforces, humans decide; what happens when an agent fails.
8. Questions.

Also available today: Claude answering from the tools through MCP ("171 months left, not 162"; "switch pays, breaks even in month 15"), with the safety layers visible.

## The cases to show

| Case | Say |
|---|---|
| DC01 | Switching to OF0211 saves ₹7,91,344.70 over the loan (what the Refinance page shows); after the switching cost of ₹49,700, ₹7,41,644.70 is left (what the Explanation page shows); break-even in month 15 of 241 |
| DC02 | Stay: only 11 months left |
| DC03 | Prepaying ₹1,00,000 on a fixed-rate loan costs a charge of ₹3,966.19 (so ₹96,033.80 reaches the loan) |
| DC04 | Prepay or invest: the person gives the return first; at 8% before tax prepaying is worth ₹10,54,734.49 against ₹9,85,506.40 |
| DC05 | 171 months left, not 162 |
| DC06 | The cheapest offer is a teaser; shown with its fees |
| DC07 | The 20.45% personal loan goes first |
| DC08 | The contract's 3.5% charges and 6-month lock-in break R5 |

## Smoke test (first thing on 24 Dec, 5 minutes)

`pytest` passes; the app starts; one live agent call works; the offline recorded run works; one PDF letter extracts; one approval is recorded; the key is not visible on screen.

## Backups and fallbacks

| Risk | Fallback |
|---|---|
| API down or key fails | Recorded-run mode: the app replays saved runs and says so on screen |
| Slow venue network | Demo mode with pre-fetched answers; phone hotspot |
| Model gives a wrong number | The number checker rejects it; after 3 tries the case is handed over. This is a feature worth showing |
| One of us unavailable | The other takes the whole schedule for that day, starting from the cut list |
| Laptop fails | The slides and the screenshots in `demo-cases/` |
| Cost cap hit in rehearsals | Raise the daily cap once and record why in the decisions log |

Kit: git tags `rc1` and `v1.0` and the repository on GitHub; recorded-run mode (or the demo model and the recorded news, D-064); screenshots of every screen in the slides; slides as a PDF and printed; a printed one-pager with a QR link to the repository. Do not apologise or explain at length if something fails: switch to the fallback.

## Q&A sheet

Written: [qa-sheet.md](qa-sheet.md). Topics: 
Why synthetic data; how it is different from lender apps; why the AI never does arithmetic; how you know a number is right; what happens when the model is wrong; how personal data is protected; what the rules are and how they were verified; what is not verified yet (GST); who would pay; what is next (real lender data, mobile app, handwritten letters).

## Honest limits to state

Synthetic data only, no live lender rates (the news is real, the loans it is applied to are made up); GST rests on secondary sources; NBFC layers are the group's proposal; dates on days 1 to 28; scanned letters are read by OCR and measured on pictures made in code; floating rates held at today's benchmark; the Document Reader was measured on a scripted reader; educational project, not financial advice.

Existing material: Week 1 presentation `presentation/LoanPilot_Presentation.pptx`.
