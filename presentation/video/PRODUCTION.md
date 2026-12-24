# LoanPilot introductory film: production document

[`LoanPilot_Intro.mp4`](<../../website video/LoanPilot_Intro.mp4>): 120 seconds, 1920 × 1080, 30 fps, H.264, stereo AAC. Captions: [`LoanPilot_Intro.srt`](<../../website video/LoanPilot_Intro.srt>).

## 1. Product understanding, checked against the code

| Claim in the film | Where it was checked | Status |
|---|---|---|
| Five agents: Document Reader, Refinance Monitor, Scenario, Planner, Explainer | `src/loanpilot/agents/`, `docs/architecture.md` | Built |
| The agents pass a case along a route fixed in code | `workflow/orchestrator.py`, `routing.py` | Built |
| Every figure comes from a deterministic engine | `src/loanpilot/engine/` | Built |
| Figures in an explanation are checked against the engine; a mismatch is rejected | `agents/explainer/explainer.py` (`number_check`), `guards.py` | Built |
| RBI rules are checked in code | `rules.py`, the Rules page | Built |
| Only a person approves; the product cannot move money or switch a loan | the Approval page, `workflow/cases.py` | Built |

**Deliberately not claimed**
- The film shows no accuracy figures: they were measured with a scripted stand-in for the AI, not the live model.
- DC02 is shown as "Stay: 11 months left". The engine stops there and compares no offers, so the film does not say that a lower rate was a worse deal.
- The Document Reader is not shown feeding the other agents. When the film was made, a confirmed letter did not yet become a loan they analyse; since D-085 (24 December 2026) it does.

## 2. Figures on screen

All are from the product's synthetic demo data.

| Figure | Source |
|---|---|
| ₹35,00,000 · 8.45% · ₹31,361.24 · 171 months | DC05, loan LN00005 |
| Repo rate 5.50% → 6.00% | The 4 December 2026 change in the dataset |
| 8.35% offer; ₹49,700.00 cost; break-even month 15; ₹7,91,344.70 − ₹49,700.00 = ₹7,41,644.70 | DC01, offer OF0211 (a teaser offer) |
| ₹3,00,000 bonus; 7% return; ₹10,43,086.32 against ₹8,49,727.28 | DC04; the 7% is the person's own assumption |
| 171 months against 119 months; 8.45% → 8.95% | DC05, scenarios and next reset |
| 10.40% and 20.45% | DC07, car and personal loans |

## 3. Storyboard and voiceover

| Time | Picture | On-screen text | Voiceover |
|---|---|---|---|
| 0:00–0:10 | Particles in the dark; four loan figures float, then connect | Your loans. Your decisions. Your future. | Every loan is more than just a number. It's a financial decision that shapes your future. |
| 0:10–0:23 | Particles gather into the website's ring; wordmark; the real home sphere | LoanPilot · Intelligent loan planning. Powered by agentic AI. | But understanding your loan, tracking changes and knowing when to refinance can be complicated. Meet LoanPilot. |
| 0:23–0:37 | Five financial variables, tangled together | Financial complexity deserves intelligent planning. | Interest rates change. Financial circumstances evolve. New opportunities appear. But knowing which decision actually benefits you requires more than a simple calculator. |
| 0:37–0:55 | A 3D network of five agents, then the real trace of a case | Five specialised agents. One coordinated intelligence. | LoanPilot brings together five specialised AI agents. Each has a distinct responsibility, working together to understand your loans, evaluate possibilities, coordinate financial planning and explain the results. |
| 0:55–1:10 | Particles become an ordered lattice; formula, real result, checks | The AI reasons. Code enforces. | But intelligence alone isn't enough when money is involved. That's why LoanPilot combines AI coordination with a deterministic financial engine, evidence checks and independent number verification. |
| 1:10–1:32 | Real screens: DC01 and DC02 refinancing, DC04 bonus, DC05 rate rise | Analyse. Compare. Understand. | From evaluating refinancing offers and comparing switching costs, to analysing prepayment against investment and understanding changing interest rates, LoanPilot helps turn complex financial scenarios into understandable decisions. |
| 1:32–1:45 | Real Explanation page, then the real Approval page with a click on Approve | Transparent reasoning. Human control. Humans decide. | Every recommendation needs a reason. LoanPilot keeps evidence and explanations visible, while ensuring the final decision remains yours. |
| 1:45–2:00 | Verdict-coloured sphere, the home page, the ring and end card | LoanPilot · Explore LoanPilot · ispfinanceagents-site.vercel.app | Because better financial decisions begin with better understanding. LoanPilot. Your loans, intelligently planned. Your decisions, always in control. |

## 4. Assets

| Asset | Origin |
|---|---|
| Product footage (10 clips) | Recorded from this repository's website and backend, running locally in demo mode. Only the "Preview" login label and a keyboard-focus outline were hidden |
| 3D particles, network, lattice, sphere | Made for this film with the website's own copy of three.js (MIT) |
| Fonts | Playfair Display and Inter, from the website |
| Voice | Synthetic voice: Kokoro-82M, voice `af_heart` (Apache 2.0) |
| Music and sound effects | Original, synthesised in `source/audio.py`; no samples |

## 5. Source files

In `source/`: `film.html` (the whole film as a function of time), `cap.js` (screen recording), `ren.js` (frame rendering), `tts.py` (voice), `audio.py` (music, effects, mix), `asr.py` (speech check), `shots.js` (demo cases). They expect one working folder with the site's `vendor/` and `fonts/` next to `film.html`, the test server on port 8124, `film.html` served on port 8200 and the Kokoro model in `tts/`.
