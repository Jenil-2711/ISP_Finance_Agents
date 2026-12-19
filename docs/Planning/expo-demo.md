# Expo demo

The Expo is on **Thursday 24 December 2026**. This is the demo script, the kit and the backup plan, from [plan.md](../plan.md) section 10. The demo needs the agents, orchestrator and screens that are still to build; what exists today is marked.

## Demo script (8 minutes, rehearsed three times)

1. **The problem**, in 30 seconds, with the one number from the presentation.
2. **Pick a borrower**; show the loan and the real rate story (repo plus spread).
3. **Event simulator:** a repo rate rise. Watch the agents work in the live trace; show the options; show the explanation with the verified numbers; **approve**.
4. **DC01 versus DC02:** one switch that pays, one that does not.
5. **Upload a PDF sanction letter** (built today): show extraction and the confirm step; show a planted hidden instruction being stopped.
6. **DC07 or DC08** as the closing case (rules in action).
7. **The safety slide:** the AI reasons, code enforces, humans decide; what happens when an agent fails.
8. Questions.

Also available today: Claude answering from the tools through MCP ("171 months left, not 162"; "switch pays, breaks even in month 15"), with the safety layers visible.

## The cases to show

| Case | Say |
|---|---|
| DC01 | Switching to OF0211 saves ₹7,91,344.70 against a switching cost of ₹49,700; break-even in month 15 of 241 |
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
| Laptop fails | Second laptop with the app installed, then the video |
| Cost cap hit in rehearsals | Raise the daily cap once and record why in the decisions log |

Kit: git tags `rc1` and `v1.0` and the repository on GitHub; a zip on two USB drives and in cloud storage; recorded-run mode and a full video of a clean run; screenshots of every screen in the slides; slides as a PDF and printed; a printed one-pager with a QR link to the repository; chargers, extension cord, phone hotspot, HDMI or USB-C adapter; the API key available without being shown on screen. Do not apologise or explain at length if something fails: switch to the fallback.

## Q&A sheet (prepare on 22 and 23 Dec)

Why synthetic data; how it is different from lender apps; why the AI never does arithmetic; how you know a number is right; what happens when the model is wrong; how personal data is protected; what the rules are and how they were verified; what is not verified yet (GST); who would pay; what is next (scanned letters, real lender data, mobile app).

## Honest limits to state

Synthetic data only, no live rates; GST rests on secondary sources; NBFC layers are the group's proposal; dates on days 1 to 28; PDFs must be text-based; floating rates held at today's benchmark; the Document Reader was measured on a scripted reader; educational project, not financial advice.

## Roast Room conditions that shape what we claim

The verdict (GO WITH CONDITIONS, Option B) asks for: 5 real messy letters read at 90% or better by 22 Dec (below 80%, ship the reader alone); 10 conversations with at least 3 payments or signed intents; 8 of 8 demo switch-or-stay answers correct, any figure not traceable to a letter line and tested code not shown; the switch answer shown as an estimate and a founder reviewing real-letter output; a test price of Rs 999 per employee who holds a loan or a Rs 4,999 to 9,999 pilot. See [roast-room](../../Agents/document-reader/roast-room/README.md).

Existing material: Week 1 presentation `presentation/LoanPilot_Presentation.pptx`.
