# Demo script (8 minutes)

For the Expo on **Thursday 24 December 2026**. Plan item 7.10. Rehearse it three times with a timer on 23 Dec.

**Before you start** (5 minutes earlier):

```bash
pip install -e ".[dev,web,mcp]"            # once; add ,ocr for the scanned-letter demo
export LOANPILOT_DATA_DIR=.expo-run         # a fresh data folder, so no old cases show
uvicorn loanpilot.backend.app:app --port 8000
```

- Live AI: also `export LOANPILOT_PROVIDER=gemini` and the key (see the [Gemini guide](../../Project-architechture/gemini-live-ai/TESTING-GUIDE.md)). With no key the app runs on the labelled demo model. Every figure is the same either way, so the demo still works offline.
- Open http://localhost:8000 in one tab and http://localhost:8000/upload in a second.
- Replay the recorded news once, so the banners are there:

```bash
curl -X POST localhost:8000/api/news/replay -H 'content-type: application/json' -d '{"planted": true}'
```

- Open the slides (`presentation/LoanPilot_Expo_Presentation.pptx`) on slide 2, "The pain".

## The script

| Time | Show | Click | Say |
|---|---|---|---|
| 0:00–0:30 | Slide 2, "The pain" | | "On a ₹50 lakh home loan, December's 0.50% rate rise adds ₹7.3 lakh of interest and 17 months if the EMI stays the same. 2.29 crore home loans face every rate change, and most people never re-plan." |
| 0:30–1:00 | Slide 3, "Our agents" | | "Five agents, one job each. Every number comes from tested code, never from the AI. The person decides." |
| 1:00–2:30 | The app: portfolio, then a rate change | Pick **B0005 · DC05**. Show the loan: rate = repo + spread, next reset. **Events** → "A rate change the engine found" → **Analyse this change** on the 4 Dec 2026 row. Watch the **Trace**. Open **Scenarios**, then **Explanation** | "The rate rose on 4 December. Watch the agents work live: each step and each tool. The engine says this loan really has **171 months left, not 162**, because its reset hasn't happened yet. Every figure in the explanation is marked as the engine's." |
| 2:30–3:00 | Approval | **Approval** → **Approve** | "Nothing happens until I approve. LoanPilot can't move money or switch a loan." |
| 3:00–4:15 | DC01 against DC02 | **B0001 · DC01** → **Events** → "Should I switch lenders?" → LN00001 → **Check offers for this loan** → **Refinance**. Then **B0002 · DC02**, same steps, LN00002 | "Switching pays here. It saves ₹7,91,344.70 over the loan; take off ₹49,700 of costs and **₹7,41,644.70 is left**. Break-even is in **month 15**. It says it's an estimate to confirm with the bank, and that the offer is a teaser. Now a different loan: **Stay**, with only 11 months left switching can't pay. LoanPilot takes no lender money, so it can say 'don't switch'." |
| 4:15–5:15 | The news search engine | **B0001** portfolio: point at the news banner (marked "Recorded news" when replayed) → **Open the case and decide** | "Every 15 minutes it reads 29 real sources, RBI and the newspapers. The AI quotes each number's exact sentence, code checks it, and the engine applies it to the loan at its next reset. The news is real; these loans are made up. We also planted an article with hidden orders to the AI: it was dropped." |
| 5:15–6:30 | Upload a letter | Second tab, **/upload**. Choose a sample letter → **Go** → show the proof sentences and **Confirm**. Then the demo **"a letter with a hidden instruction aimed at the AI"** → **Go** | "The Document Reader reads the sanction letter and shows where each value came from. I check and confirm. A letter hiding an instruction for the AI is stopped, and nothing reaches the decision." |
| 6:30–7:15 | DC08, rules in action | **B0008 · DC08** → **Rules** (top bar) | "A business loan whose contract has 3.5% charges and a 6-month lock-in. RBI's rule R5 doesn't allow them, and the rules panel shows what the contract says against what the rules allow." |
| 7:15–8:00 | Slide 4, "Where you stay in control", then slide 10, "Honest limits" | | "The AI reasons, code enforces, humans decide. Any failure hands over to a person with a saved checkpoint. What we don't claim: the loans are made up, and accuracy was measured on a scripted stand-in. Questions?" |

## If something goes wrong

Don't apologise or explain at length. Switch to the fallback and carry on.

| Problem | Do this |
|---|---|
| No internet, or the AI key fails | Carry on: the app falls back to the demo model and says so in the footer. The figures don't change |
| The news check can't reach the sites | Use the recorded news (already replayed above). It says "Recorded news" on screen |
| A case hands over | Show it: "it stops and asks rather than guess". The trace shows why. **Resume** after giving the value |
| The app won't start | Show the screenshots in `demo-cases/DC0*/screens/` and the slides |
| Running long | Skip DC08 (6:30–7:15) |

## Cases to have ready as backups

DC03 (a fixed loan where prepaying costs ₹3,966.19), DC04 (prepay or invest at 8% before tax), DC06 (the cheapest offer is a teaser) and DC07 (which loan first: the 20.45% personal loan). Steps for each are in [demo-cases/](../../demo-cases/README.md).
