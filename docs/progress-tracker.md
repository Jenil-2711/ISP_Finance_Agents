# Progress tracker

Compared with the [master plan](plan.md). Status key: `[x]` done and checked · `[~]` partly done · `[ ]` not started.

Last updated: Wed 23 Dec 2026. Tests: 1,661 passing, 0 failing (25 of them need a Postgres database and are skipped without one). Expo: Thu 24 Dec. Build deadline: Tue 22 Dec, 18:00.

## Where we are

Wed 23 Dec. The build is finished and the hardening is done: reviews, edge-case matrix, failure drills, a second browser and the full regression (see "Hardening and reviews" below). Left: the live-AI runs, the rehearsals, printing, the two tags and the Expo-morning smoke test. As it stood on Sun 20 Dec: all five agents, the orchestrator (L5), the backend and all 12 screens are built and tested (screen 11 lives on the trace page, screen 12 is its own page), the eight demo cases run end to end in the app, the Monitor batch over all 1,000 borrowers is clean, the real AI prices and cost caps are set, and the Document Reader reads scanned letters (photos and scanned PDFs) by OCR on this computer. The Refinance Monitor's news search engine (D-062) reads real news every 15 minutes and is built and tested offline, and has read the live sites on the hosted backend since 22 Dec. Tests run on scripted stand-ins for the AI. Gates G0, G2, G3, G4 and G5 each need a live-AI check and have not formally passed.

| Level | Name | Plan days | Status |
|---|---|---|---|
| Baseline | Data, engine, rules, guards, 49 skills, Week 1 slides | to 14 Dec | Done |
| L0 | Foundations | 15 Dec | **Done** (except the live-AI items) |
| L1 | Engine gaps | 15–16 Dec | **Done** |
| L2 | Agent runtime | 16–17 Dec | **Done** (except the first live-AI test) |
| L3 | Document Reader | 16–18 Dec | **Done** (ahead of plan; measured with the scripted demo reader) |
| L4 | The other four agents | 17–19 Dec | Role cards done (4.1); Scenario (4.2), Planner (4.3), Refinance Monitor (4.4) and Explainer (4.5) done: all five agents are built |
| L5 | Orchestration and approval | 19 Dec | **Built and tested offline** (scripted stand-ins; the live check is still to do) |
| L6 | Backend and interface | 18–21 Dec | **Done**: backend (6.1 to 6.3) and screens 1 to 12 (11 on the trace page, 12 at `#/about`, D-056) |
| L7 | Integration and 8 demo cases | 20–21 Dec | **Done**: 8 demo cases end to end (7.1 to 7.8), batch over all 1,000 borrowers (7.9), demo script (7.10) |
| L8 | Hardening and freeze | 22 Dec | **Done 23 Dec**, except the `rc1` tag (waits for the owner) |
| L9 | Exhaustive testing and Expo | 23–24 Dec | Edge cases, drills and second browser done; rehearsals, `v1.0` and the smoke test to do |

---

# COMPLETED

## Baseline (before 15 Dec)
- [x] Repository, README, licence, Python project, project-evolution log
- [x] Synthetic dataset v1 (1,000 borrowers, 1,483 loans, 16 lenders, 216 offers, 8 demo cases), frozen with checksums
- [x] Calculation engine: EMI, schedules, total cost, offers, re-planning, scenarios, refinancing, watching, loan status
- [x] RBI rule checks R1 to R7 verified (R8, GST, on secondary sources only)
- [x] Guards (privacy masking, number checker, hidden-instruction screen), saved records, checkpoints, retry, hand-over, run log, cost cap
- [x] 49 skills written; 42 with tested code; two independent reviews (40 findings fixed); per-skill test runner
- [x] Week 1 presentation

## L0 Foundations
- [x] 0.1 Baseline test run green; 0.7 models named in code
- [x] 0.8 `.env.example` (names only) and a secret scanner (`scripts/secret_scan.py`) with 31 tests; the repository is clean
- [x] 0.9 Architecture v2 (`docs/architecture.md`): the picture, parts and contracts, event schema, agent-chosen routing, endpoints, safety rules, decisions
- [x] 0.10 Wireframes for the 12 screens (16 Dec; kept in `docs/wireframes/original-plan-2026-12-16/`). The screen flow was redrawn to match the live website on 23 Dec (`docs/wireframes/`)
- [x] 0.11 Owner: Jenil owns every item (D-040)
- [x] 0.12 Decisions D-032 to D-040 written; 0.13 tracking in place (PR #9 and #10 merged)

## L1 Engine gaps
- [x] 1.1 Schedule (skill 09) and 1.2 refinance alert code (skill 19)
- [x] 1.3 Chart data (`engine/chartdata.py`): balance, interest and principal (with part-prepayments), EMI against tenure (never past the legal maximum), break-even curve, scenario rows; checked against the engine on all 1,483 loans
- [x] 1.4 Case state machine (`workflow/cases.py`): only a person can decide; an unverified proposal can only be rejected; a forged saved case is refused
- [x] 1.5 DC06 decided: keep the data frozen, change the story (D-038)
- [x] 1.6 Skill map and skill test report kept in step; ADR 0001 applied in the engine

## L2 Agent runtime
- [x] 2.1 to 2.5 Model interface, fake client, tool registry, safe run loop, offline tests
- [x] 2.7 26 tools (24 engine tools and 2 skill tools; `run_custom_scenario` was added on 18 Dec, so it was 25 until then); values only the person can give (the repricing fee, the expected investment return) are not tool inputs, so an agent cannot guess them
- [x] 2.8 Skill loader (`skills.py`): headers first, full steps on demand
- [x] 2.9 Test that every tool names real skills and every coded skill has a tool or a stated reason
- [x] 2.11 Dependencies declared
- [x] Routing (`workflow/routing.py`, D-039): the agents choose the next step, code enforces what is allowed (no skipping the Explainer or the number check, no approval without a passed check, repeat and step limits, three refusals hand over)

## MCP and tool safety (from the workshop notes, all done)
- [x] MCP server (`mcp_server/`) with 26 read-only tools and a demo client; five-question server card, connect guide and before-and-after table in `docs/mcp/`
- [x] Read-only tools declared and enforced; an output line on every tool card
- [x] Output gates (impossible or oversized results refused), checked on 14,959 calls across every loan and borrower with no false refusals
- [x] Each agent's tool list built from its role card; text inside tool results and reported values screened for hidden instructions
- [x] `.claude/settings.json` project permissions

## L4 The other four agents (started)
- [x] 4.1 Role cards for all five agents (`Agents/*/role-card.md`), tested against the tools and skills that exist
- [x] 4.2 Scenario agent (`src/loanpilot/agents/scenario/`, 51 tests, `Agents/scenario/`): options table built by code from the engine's results (D-042), the person's values and own what-ifs enforced, stops in code, no AI text in the outcome (D-044); grilled, prototyped (version A), independently reviewed (all findings fixed); all 1,483 loans and 11,188 options equal the engine's (scripted stand-in for the AI)
- [x] 4.3 Planner agent (`src/loanpilot/agents/planner/`, 85 tests, `Agents/planner/`): only the engine's first choice among unflagged options can be recommended (D-043), reasons in words only with the engine's figures shown by code (D-044), route chosen once through `choose_next_step`; grilled, prototyped (version A), independently reviewed (all findings fixed); on all 1,483 loans nothing else is ever accepted (scripted stand-in for the AI); DC03, DC04, DC05, DC07, DC08 covered, DC01, DC02, DC06 wait for the Monitor
- [x] 4.4 Refinance Monitor (`src/loanpilot/agents/refinance_monitor/`, 51 tests, `Agents/refinance-monitor/`): the verdict (Switch, Stay, Negotiate, Wait) is derived by code from the engine's checks and the AI can only record it (D-045); the lender's fee is asked for, never assumed; DC01 Switch, DC02 Stay, DC06 Stay naming the teaser; grilled first, prototyped (version A), independently reviewed (all findings fixed); all 1,483 loans: 22 Switch, 1,183 Stay, 278 Wait, none differing from the independent check. Negotiate cannot be shown on dataset v1.
- [x] 4.5 Explainer (`src/loanpilot/agents/explainer/`, 127 tests, `Agents/explainer/`): the AI writes sentences with slots and code fills every figure from the engine (D-046); digits, number words, misplaced figures and forbidden phrases are refused; three tries, then the engine's figures as a table; grilled first, prototyped (version B), independently reviewed (2 High findings, all fixed or stated as limits); 1,483 loans and 1,000 borrowers: 2,476 explanations, 21,302 figures, none differing, 2,967 corrupted texts each refused for the right reason. No code can fully check that the AI's words are true.

## L5 Orchestration and approval (19 Dec)
- [x] 5.1 Orchestrator (`workflow/orchestrator.py`): runs the fixed route per event, saves the proposal, stops at the person's approval; one combined plan when there are several decisions (D-049); a refinance case goes Monitor to Explainer (D-048)
- [x] 5.2 Approval flow: the decision is recorded (skill 42) and an approved or changed plan is saved as the baseline (skill 43); a decision is final; personal data in the person's words is refused
- [x] 5.3 Checkpoint and resume: `recover` hands over a case cut off by a restart, `resume` runs it again (from the start, D-049); also proved with a real server killed with `kill -9` mid-case
- [x] 5.4 Hand-over on every failure: a failure at any step, in any of the agents, ends in a hand-over with a saved checkpoint; a value only the person can give is asked for, never assumed
- [x] 5.5 Tests: kill and resume, a failure at each step (two kinds, five routes), the number check, the cost cap, privacy, two cases at once (44 tests; three deliberate breakages were all caught)

## L6 Backend (6.1 to 6.3, 19 Dec)
- [x] 6.1 Endpoints (`backend/app.py`): borrowers, loans, charts, rules, events, cases, decision, resume, the person's fee and expected return, health; the Document Reader's routes are part of the same app, unchanged
- [x] 6.2 Live stream of the agents' steps (server-sent events, numbered, resumable with Last-Event-ID)
- [x] 6.3 SQLite storage (`workflow/sqlite_store.py`): cases, trace, decisions, baselines, checkpoints, the person's values, the day's spending
- [x] A labelled demo model (`backend/demo_model.py`) so the app runs with no AI key, and says so (28 backend tests)

## Hardening and recovery (19 Dec)
- [x] The SQLite store reads under the same lock as its writes; a new case gets its id from the store in one step (`add_case`), so two cases can never take the same id
- [x] Recovery after a restart hands over a case cut off while "analysing" and one cut off while still "new" (opened, never run); checked on real killed servers
- [x] The repo map was regenerated (its test had been failing on `main` since the previous merge)
- [x] New tests: a store hammered by nine threads, id allocation, recovery of a case that never ran; the concurrency test prints each case's state if it fails
- Taken off the list (D-063): one intermittent test failure in a full run (a concurrency test) was not reproduced and its cause is unknown; the store was hardened and the test now explains itself if it fails again. Re-tried on 20 Dec: 210 runs and four full runs under load, all passing

## L6 Screens 1 to 3 (19 Dec)
- [x] Screen 1, portfolio home: pick a borrower, income, EMI burden, spare money, savings, the engine's affordability check, rate-reset warnings, the loans table
- [x] Screen 2, loan detail: rate as benchmark plus spread and the next reset, EMI, balance, months left (171 for DC05), interest paid, the approved plan, three charts
- [x] Screen 3, event simulator: the real benchmark changes (each with an Analyse button), income change, bonus (the return is asked for), switch or stay, which loan first, a list of cases started (D-050)
- [x] One page served by the backend at `/` (plain JavaScript, no build step, nothing from the internet); the Document Reader's screen is now at `/upload`; every screen's code, screen 9's page included, is in one folder, `src/loanpilot/screens/`
- [x] `rate_story` in the engine service (proved coherent on all 1,483 loans), `GET /api/benchmark-changes`, an allow-list for `/static`
- [x] 27 new tests, and a browser check (`scripts/check_screens.js`, 50 checks at a laptop and a phone size); repo map regenerated
- [x] Screen 9 joined the website: it has the shared top bar and footer (`shell.js`, used by every screen), a borrower picker and links back into the website; run on its own it is unchanged; a phone overflow in screen 9 fixed (browser check now 90 checks, including screen 9 and the standalone reader)
- [x] Moved after the build: every screen's code, screen 9's page included, now lives in one folder, `src/loanpilot/screens/` (with a README); re-tested end to end on a real server and in a real browser (screens 1 to 3: 50 checks; screen 9 at `/upload` and in the standalone reader: 18 checks)

## Rupees only everywhere (19 Dec)
- [x] **Rupees only everywhere** (D-051): the AI-cost display, the cost caps, `.env.example`, the setup and architecture docs; `/api/health` says `"currency": "rupees"`. The prices (3 and 15 per million tokens) and the caps (2 per case, 20 per day) are placeholders in rupees, not a real price list, and understate a real AI's cost
- Taken off the list (D-063): a live rupee-dollar rate checker (not built; D-051)

## L5 follow-up: what the orchestrator saves for screens 4 to 8 (19 Dec)
- [x] A proposal now saves the options, warnings, assumptions, the Monitor's evidence, the Planner's reasons and the explanation split into text and engine figures; a hand-over saves why it stopped, what is needed (`investment_return`, `conversion_fee`, `event_detail`) and the checkpoint; a `cost` event (in rupees) follows every step (D-052)
- [x] The demo model's explanations now carry real engine figures, so a demo case shows marked figures like a live one
- [x] 8 new tests (1,172 in all); nothing the agents, the store or the stream did before was changed

## L6 Screens 4 to 8 (19 Dec)
- [x] Screen 4 live agent trace (live, with reconnection; each tool's engine result on request; cost in rupees against the caps), screen 5 scenario comparison (options and what-if tables with charts), screen 6 refinance view (verdict, cost lines, margin check, break-even chart), screen 7 explanation panel (text with each figure marked as the engine's, assumptions, what the number check did), screen 8 approval (Approve, Change, Reject; a compact bar on every case page) (D-052)
- [x] Hand-over shown on the trace: why it stopped, a form for the expected return or the lender's fee, Resume; the shared bar has a Trace item
- [x] 24 new tests (1,196 in all); browser check `scripts/check_case_screens.js`: 1,269 checks at eight sizes from 320 px wide to 1920, every kind of case (switch, stay, negotiate, wait, rate change, bonus, income, loan order, hand-over, cost cap, bad text), the decision flows, a live slow trace with a dropped connection, odd streams; `scripts/check_screens.js` updated (88 checks)

## L7 Demo cases and screen 10 (19 Dec)
- [x] **All eight demo cases run end to end through the app** (the real backend, agents, engine, database and live trace, on the demo model) and are **stored together in `demo-cases/`**: one folder per case (story, steps to click, the engine's figures, `record.json`, 8 to 10 screenshots) plus an index; each ends "waiting for approval" (D-053)
- [x] Screen 10, the rules panel (`#/rules/<loan>`, a Rules item in the top bar, a chip in every case header): what the rules allow against what the contract says, the rule that decided it, the contract terms the rules do not allow (DC08: three break R5), every rule with its verification status
- [x] Found by running the cases and fixed: prepay-or-invest was never shown (now side by side on the Scenarios page); the which-loan-first ranking was not shown (now on the Explanation page); a which-loan-first question with no amount ended in an "unexpected problem" instead of asking for the amount; amounts showed as "₹100000.0" in titles; the demo's sentence read "Pay down put the money into…"; scenario charts were drawn at the wrong width (tiny text on a phone); the top bar wrapped badly between 770 and 1280 px wide
- [x] Tests: `tests/demo_cases` re-runs every case and compares it with its stored record, and checks what each case must show; `scripts/check_demo_cases.js` drives each case through the website (picker, Events box, trace, every page, the rules panel) at four sizes and compares what the app saved with the record
- [x] **One meaning of a prepayment's amount in every tool** (D-054, the owner agreed): all the money spent, charge included; `replan_part_prepayment` now takes the charge out of the amount, so DC03 shows one charge (₹3,966.19) everywhere; skill 22, the calculations doc and the DC03 figures in the docs were updated
- [x] DC07 keeps the owner's ₹1,00,000 (16.86%, the free home loan ranks before the car loan within 0.10 points); the plan's 15.65% is for ₹3,00,000 into each loan, and `docs/demo-cases.md` says so

## Prices, caps, screen 12 and the batch run (20 Dec)
- [x] 0.6 **Real AI prices and cost caps** (D-055): Claude Sonnet 5.5's list price at a fixed 90 rupees per dollar, ₹180 and ₹900 per million tokens (`llm.DEFAULT_PRICING`); caps ₹50 a case and ₹500 a day, set from the demo cases' measured input (about 8,000 to 20,000 tokens a case; a case should cost about ₹5 to ₹25). The environment still overrides both; an empty setting counts as not set. In demo mode the cost box says it is not real spending. The demo records changed by one line each (the demo cost). Provisional until the first live cases are measured
- [x] **Screen 12, the disclaimer and privacy page** (`#/about`, D-056), linked from every footer; screen 11 stays on the trace page
- [x] **The switch answer shown as an estimate**: "An estimate: confirm with your bank before you act." right under the verdict on the Refinance view (the full note was already at the bottom of the refinance, explanation and approval pages)
- [x] 7.9 **Monitor batch over all 1,000 borrowers** (D-057, `python -m loanpilot.agents.refinance_monitor.batch_run`): 1,483 open loans through the whole app on the demo model in 94 s; 1,354 waiting for approval (Stay 1,054, Switch 22, Wait 278), 129 handed over asking for the lender's fee; 0 crashes, 0 unexplained alerts; median 44 ms a case ([batch-run.md](../Agents/refinance-monitor/reports/batch-run.md))
- [x] The intermittent concurrency failure: not reproduced in 210 runs of the three concurrency tests (150 of them six at a time) and four full runs under load; no change made
- [x] Roast Room conditions removed from the plan (D-058)
- [x] 8 new tests (1,247 in all); browser checks: `check_screens.js` 100/100 (screen 12 added), `check_case_screens.js` 1,582/1,582 (the estimate label added), `check_demo_cases.js` 535/535 (screenshots refreshed)

## Live AI on Gemini's free tier (20 Dec, D-061; smoke test passed)
- [x] Gemini client behind `LLMClient` (no agent changed), the `LOANPILOT_PROVIDER` setting, the demo model as default and fallback, a request pacer and a daily count, prices 0 rupees, 40 tests with a fake Gemini; all 1,339 tests pass. See [Project-architechture/gemini-live-ai/](../Project-architechture/gemini-live-ai/README.md)
- [x] Smoke test: one live call, then DC01 live, on the team's Mac (20 Dec; reported working by the team). Step-by-step guide for any laptop: [TESTING-GUIDE.md](../Project-architechture/gemini-live-ai/TESTING-GUIDE.md)
- [ ] All 8 demo cases live and a report; the Document Reader accuracy live over two days; real token use per case (labelled "tested on Gemini Flash-Lite, not Claude")

## Scanned letters read by OCR (20 Dec, ticket 08)
- [x] **The Document Reader reads scanned letters** (D-060, superseding D-034): a photo (JPG or PNG), up to 5 photos of one letter's pages, or a scanned PDF, read by RapidOCR on this computer (offline; the optional `ocr` extra). The OCR text is cleaned by fixed rules that only undo known slips, then follows the same rules as a text PDF; the screen says it was a scan and asks the person to check every value. On a scan, values after personal labels are masked too, so a misread PAN is still hidden
- [x] Upload screen: a PDF or several photos; "Reading…" while it reads; a "Read from a scan" banner; two new hard cases (a scanned photo, a rough phone photo); `/api/read` takes a photo, `/api/read-pages` takes several
- [x] Scan accuracy ([scanned-letters/](../Agents/document-reader/scanned-letters/README.md)): clean scans 936 of 944 fields found and right (one letter handed over: the OCR lost its rate line), rough phone photos 957 of 960, scanned PDFs 159 of 160, two-page photos 160 of 160; **no wrong value shown as found; nothing personal sent to the AI**; 8 of 8 difficult scans handed over. Text PDFs unchanged (960 of 960)
- [x] 48 new tests (`test_ocr.py`); browser check `check_screens.js` 106/106 (a scan demo and a real two-photo upload added)

## News search engine inside the Refinance Monitor (20 Dec, D-062; built offline)
- [x] **The Monitor's "brain", not a new agent**: every 15 minutes the web server reads 29 sources (17 official, 12 newspaper, `news/sources.json`); code filters first (new link, last 7 days, loan-type keywords); the live AI reports each number with its exact sentence; code checks the sentence, number, direction and loan type and does any subtraction; official sources outrank newspapers; the engine applies the move (`engine/market_move.py`); a case opens through the normal route for the demo borrowers; a banner on the portfolio and loan screens; the footer says running, partly paused or paused ([news-search-engine/](../Agents/refinance-monitor/news-search-engine/README.md), ticket 08)
- [x] Recorded news (the RBI repo hike of 7 Oct 2026, SBI's home-loan rise, and one planted article) replays through the same steps and says "Recorded news"; replayed on the demo model: the planted article stopped, 6 cases (one per affected loan, since D-065), all waiting for approval
- [x] Merged onto the Gemini work: uses the chosen live AI directly, never the demo fallback; `httpx` and `feedparser` in the `web` extra; `POST /api/events` refuses a market move given by hand; 31 new tests (1,359 in all)

## Hardening and reviews (23 Dec)
- [x] **Edge-case matrix** ([edge-case-matrix.md](edge-case-matrix.md)): every row of plan section 9 and the news engine's own rows, each with its test; all pass
- [x] **Failure drills** on real servers (`scripts/failure_drills.py`): AI down, invalid key, daily limit, nonsense answers, cost cap, bad files, `kill -9` in the middle, no internet: 26 of 26 checks
- [x] **Security, prompt-injection and privacy review** ([security-review.md](reviews/security-review.md)): 6 findings fixed, limits stated
- [x] **Independent review of the news search engine** ([news-search-engine-review.md](reviews/news-search-engine-review.md)): 10 findings, all fixed (D-075)
- [x] **A second browser**: every page of both websites in Firefox at two sizes (`scripts/check_second_browser.py`); it found demo case 1's explanation running off a phone screen on the 3D site, now fixed
- [x] The demo-case browser check follows the wording of D-068 again
- [x] Offline fallback written down: the demo model and the recorded news; no recorded-run mode (D-074)

## The course deck on agent security (23 Dec)
- [x] Six points of the deck that were not done yet ([docs/security/](security/README.md), D-077 to D-079): the attack score (5 of 5 before, 0 of 5 after), the risk list, the log of refused tries, an approval only a person can give, key files out of a coding agent's reach, a plan for each key
- [ ] Switch Supabase to the small database login (after the Expo; SQL in [keys-and-leaks.md](security/keys-and-leaks.md))
- [x] Seven more ideas (D-080 to D-083): invisible text in a PDF, reworded orders in four languages, limits for each person, listed news sites only, alerts, a run log that lasts, and the script that tests the live AI
- [ ] Run `python scripts/red_team_live.py` once with the Gemini key (about 30 requests)
- [ ] Open hole: cleverly worded orders pass the word filter (they change no value)

## L3 Document Reader (agent 1)
- [x] 3.1 Dataset v1.1: 60 sample sanction letters (not 58: the data has 60), with checksums and tests
- [x] 3.2 and 3.3 Difficult and adversarial letters: missing field, two loans, hidden instruction, not a loan, corrupt, empty, scanned (307 cases, built in code)
- [x] 3.5 PDF text extraction; 3.6 reader with masking, screening, citations and the engine's checks
- [x] 3.7 Confirmation flow (edit, check, cancel, confirm; every change recorded)
- [x] 3.8 Accuracy: 960 of 960 fields on 60 letters, 307 of 307 difficult letters (scripted demo reader)
- [x] 3.9 Scanned images refused politely (superseded on 20 Dec: scanned letters are now read by OCR, D-060)
- [x] Confirmation screen (version B) as a web app, nine screenshots of its states
- [x] Independent review: 10 findings, all fixed with tests

## L6 Interface (partly)
- [x] 6.12 Upload a PDF and confirm the details (screen 9)
- [x] 6.14 (agent 1 only) Hand-over and error states

## Submission work (not in the master plan, all done)
- [x] Spec-driven procedure for agent 1: 19-question grilling, glossary, ADR 0001, prototype (A, B, C; we chose B), spec, 7 tickets, build, review, look-back
- [x] Roast Room: verdict GO WITH CONDITIONS, Option B
- [x] 500-word reflection note (.docx)
- [x] Repository organised: `Agents/document-reader/`, code in `src/loanpilot/agents/document_reader/`, tests in `tests/agents/document_reader/`, PR #9 merged
- [x] Folder renamed `agents/` to `Agents/` (committed on the branch, pull request not yet opened)

---

# REMAINING (in order)

## Thu 17 Dec: L4 (slipped to 18 Dec)
- [x] 4.3 Planner agent: done 18 Dec (see Completed); DC01, DC02 and DC06 wait for the Monitor (4.4)

## Fri 18 Dec: L4 and backend
- [x] 4.4 Refinance Monitor agent: done 18 Dec (see Completed)
- [x] 4.5 Explainer agent: done 18 Dec (see Completed)
- [x] 6.1 to 6.3 Backend for all agents: done 19 Dec (see Completed)

## Sat 19 Dec: L5
- [x] 5.1 to 5.5 Orchestrator, approval flow, checkpoint and resume, hand-over, tests: done 19 Dec (see Completed)
- [x] Screens 1 to 3 (portfolio, loan detail, event simulator): done 19 Dec (see Completed)

## Sun 20 Dec: L6 and L7
- [x] Screens 4 to 8 (live agent trace, scenarios, refinance view, explanation panel, approval): done 19 Dec (see Completed)
- [x] 7.1 to 7.4 Demo cases DC01 to DC04 end to end: done 19 Dec (see Completed)

## Mon 21 Dec: finish the build (code complete 23:00)
- [x] Screen 10 (rules panel): done 19 Dec (see Completed)
- [x] Screens 11 and 12: done 20 Dec (see Completed; D-056)
- [x] 7.5 to 7.8 Demo cases DC05 to DC08 (DC06 per D-038): done 19 Dec (see Completed)
- [x] 7.9 Monitor run over all 1,000 borrowers: done 20 Dec (see Completed)
- [x] 7.10 demo script (8 minutes, news search engine included): done 20 Dec ([demo-script.md](Planning/demo-script.md))
- [x] Recorded-run mode: not built; the demo model and the recorded news are the offline fallback (D-074, 23 Dec)
- [ ] Gates G6 and G7: every screen on the live model; the demo end to end in 8 minutes or less

- [x] The hosted site on the live AI: a case pauses at the daily limit and carries on by itself from its checkpoint (D-066), cases kept in Supabase's Postgres, the sign-in lock on the backend (D-067), the Demo tour button (D-068): done 21 Dec ([028](../project-evolution/028-live-ai-pause-sign-in-tour.md))
- [x] Put `GEMINI_API_KEY` and `LOANPILOT_DATABASE_URL` in Render's dashboard, then one live case on the hosted site: done 22 Dec (the Demo tour's case reached approval on Gemini, saved in Supabase)
- [ ] Re-record the "Try it" runs on the live AI

## Tue 22 Dec: buffer, close, freeze (hard deadline 18:00)
- [x] `test_a_scanned_pdf_with_nothing_to_read_hands_over_asking_for_a_clearer_scan` skips when the OCR engine is not installed: done 20 Dec (full suite green: 1,359 passed, 12 skipped)
- [x] Security review, prompt-injection review, secret scan; masking confirmed: done 23 Dec ([security-review.md](reviews/security-review.md))
- [x] Fresh-clone install test, from the README only: done 23 Dec in a clean Linux environment (Python 3.13); repeat on the Expo laptop
- [x] Full regression: pytest, `scripts/test_each_skill.py`, dataset v1 and v1.1 checksums, the browser checks of both websites: done 23 Dec
- [x] Documentation final: README status, architecture, Expo notes, decisions log, project-evolution entry 027, skill test report regenerated, known limitations: done 20 Dec (re-check after any later change)
- [x] Known-bugs list, ranked by severity: done 20 Dec ([known-bugs.md](known-bugs.md))
- [ ] Tag `rc1`; feature freeze
- [x] The switch answer shown as an estimate to confirm with the bank: done 20 Dec (see Completed)

## Wed 23 Dec: exhaustive testing (L9)
- [x] Full edge-case matrix (plan section 9), the news search engine's cases included: done 23 Dec ([edge-case-matrix.md](edge-case-matrix.md))
- [x] Failure drills: AI down, cost cap, corrupt PDF, restart mid-run, invalid key, no internet: done 23 Dec (`scripts/failure_drills.py`)
- [x] Every screen on two sizes and a second browser (Firefox): done 23 Dec
- [ ] Three timed rehearsals; fix bugs, most serious first (severity 1 and 2 by 20:00); optional extras only if every condition in plan section 9 holds
- [ ] Tag `v1.0` by 20:00

## Expo kit (ready by 23 Dec)
- [x] Slides updated (the news search engine included) and exported as a PDF: done 20 Dec ([presentation/](../presentation/README.md)); print a copy
- [x] Q&A sheet (the news search engine included) and `docs/Planning/expo-demo.md` brought up to date: done 20 Dec ([qa-sheet.md](Planning/qa-sheet.md))
- [x] One-pager with a QR link to the repository: done 20 Dec ([LoanPilot-one-pager.pdf](../presentation/one-pager/LoanPilot-one-pager.pdf)); print it

## Thu 24 Dec: Expo
- [~] Smoke test, 24 Dec (cloud machine, demo model): pytest 1,661 of 1,661 (the 38 Postgres tests included, on a throwaway database), the app starts, the offline run, one PDF read, the hidden-instruction letter stopped, one approval recorded, one news replay (the planted article dropped), the key not visible, and the full browser check of the 3D website: all pass. The hosted backend answers in live mode
- [ ] The smoke test's one live call today: needs a signed-in person on the live website (start one case)
- [ ] Dismiss the six wrong news banners on the live website (B0001, B0002, B0004 to B0007): made on 23 Dec at 04:54 UTC from "Compare 36 lenders offering interest from 7.40% onwards", before the fix of that day. The code now refuses that sentence; the old banners stay until dismissed

## Needs the live AI connected (cannot be finished on the scripted reader)
- [x] 0.3 to 0.5, 2.10 One live call and a live case: done on Gemini on 20 Dec (D-061; the Claude path has never been run)
- [x] 0.6 Real model prices and the cost cap: done 20 Dec (see Completed; D-055)
- [ ] All 8 demo cases on Gemini, with a short report labelled "tested on Gemini Flash-Lite, not Claude"
- [ ] Re-run the Document Reader accuracy report with the live AI (over two days)
- [ ] Real token use per case; update the provisional caps (D-055)
- [ ] 4.6 Recorded live-model checks on the 8 demo cases

## News search engine (Refinance Monitor, D-062)
- [x] One live check against the real sites: done on the hosted backend on 22 Dec. It found a real problem, an article looking back at old moves read as new ones; fixed (D-069, [029](../project-evolution/029-news-looking-back-and-memory.md))
- [ ] Watch Gemini's free limit: the news check and the cases share the 500 requests a day
- [x] The SBI-after-RBI double count: fixed by widening the follow-up rule (D-065); one case and one banner per loan
- [x] The four choices the plan left open: confirmed as they are (D-065)
- [x] Notification: the banner for the Expo; SMS to the person's phone after the Expo (D-065)
- [x] Short independent review of the news search engine: done 23 Dec (D-075)
- [x] The news replay (and the planted article) is in the demo script, the edge-case matrix and the Expo-morning smoke test

Taken off this list at the owner's request (D-064): a founder reviewing every real-letter output, the backup video, the second laptop. Earlier (D-063): wiring the rule book into the agents, the rupee-dollar rate checker, the intermittent concurrency failure, real lender data and the employer pilot, the `v1.0` zip on USB drives and cloud storage, chargers and adapters, and having the API key on the day without showing it.
