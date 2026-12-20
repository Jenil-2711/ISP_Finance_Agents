# Master plan: 15 December to 24 December 2026

This is the final plan for building, testing and presenting LoanPilot. It replaces the first draft of the plan (Day 1 to Day 14). Every change to it is recorded in [`project-evolution/`](../project-evolution/README.md).

## 1. Fixed dates and rules

| Item | Date | Rule |
|---|---|---|
| Today / start | Tue 15 Dec | Level 0 starts |
| **Target code complete** | **Mon 21 Dec, 23:00** | All features built and merged |
| **Hard build deadline** | **Tue 22 Dec, 18:00** | Nothing is "still being built" after this. 22 Dec is also the buffer day. |
| Feature freeze | Tue 22 Dec, 18:00 | Release candidate `rc1` tagged. From now only bug fixes. |
| Exhaustive testing and edge cases | Wed 23 Dec | Bug fixes only, plus new features only if the conditions in section 9 are met |
| Final freeze | Wed 23 Dec, 20:00 | Tag `v1.0`. Nothing changes after this except configuration. |
| **Expo** | **Thu 24 Dec** | Set up, smoke test, demo |

Calendar: 15 Dec is a Tuesday. Build days are 15 to 22 Dec (8 days). Test days are 23 Dec and the morning of 24 Dec.

Owners: **J** = Jenil, **P** = Jay, **C** = Claude (pairs on code, tests and reviews, on request). The split below is a proposal; change it on Day 1 and write the change in the decisions log.

Working assumption: about 6 to 8 focused hours a day each. Every day keeps its last hour free as daily buffer; do not plan into it.

## 2. What exists today (baseline, 15 Dec)

- Frozen synthetic dataset v1 (1,000 borrowers, 1,483 loans, 16 lenders, 216 offers, 8 demo cases) with checksums.
- Calculation engine, rule checks (RBI rules R1 to R7 verified; R8 GST at 18% on secondary sources), privacy masking, number checker, prompt-injection screen, saved records, retry, hand-over, cost cap: 42 of 49 skills with tested code.
- 310 passing tests; per-skill test runner and report.
- Week 1 presentation (8 slides).

Not built: the skills that need the AI model (01 read document, 14 recommend plan, 28 choose calculations, 29 build scenario set, 36 recommend refinance decision, 39 explain result), the person-facing steps (04 confirm details, 41 request approval), the code for 09 and 19 where only part exists, the agents, the Document Reader, the sample sanction letters (dataset v1.1), the user interface, end-to-end tests and the Expo kit.

## 3. Decisions made on 15 Dec

| ID | Decision |
|---|---|
| D-032 | Agents use the **Claude API with tool calling**. The agent chooses and explains; every number comes from the engine functions exposed as tools. The internet is available at the Expo; an offline fallback is still built (section 10). |
| D-033 | The interface is a **full web app**, not a command line: FastAPI backend, a single-page frontend, live streaming of the agents' steps. It must look impressive: dashboard, charts, an event simulator and a visible agent trace. |
| D-034 | The Document Reader accepts **text-based PDFs only**. Scanned images are a future update and out of scope. **Superseded on 20 Dec by D-059:** scanned letters (photos and scanned PDFs) are read by OCR on the borrower's computer. |
| D-035 | The API key is **never committed**. It lives in an environment variable or the environment's secret store, loaded from `.env` (git-ignored). `.env.example` shows the names only. |

## 4. Levels overview

Each level has an objective, an owner and a "done" check. **The next level does not start until its gate passes**, except where a level is marked parallel. If a gate fails, use section 8.

| Level | Name | Days | Objective | Gate |
|---|---|---|---|---|
| L0 | Foundations | 15 Dec | API access works, decisions closed, design v2 written, tracking set up | G0 |
| L1 | Engine gaps | 15 to 16 Dec | The remaining engine code exists and is tested; DC06 resolved | G1 |
| L2 | Agent runtime | 16 to 17 Dec | One safe, tested way for an AI agent to call the engine | G2 |
| L3 | Document Reader | 16 to 18 Dec (parallel with L2, L4) | Sample PDF letters exist; the reader extracts loan terms and a person confirms them | G3 |
| L4 | The agents | 17 to 19 Dec | Scenario, Planner, Refinance Monitor and Explainer work on their own | G4 |
| L5 | Orchestration and approval | 19 Dec | A real event flows through all agents to a person's approval, and can be resumed | G5 |
| L6 | Backend and user interface | 18 to 21 Dec (parallel) | The impressive web app on top of L5 | G6 |
| L7 | Integration and demo cases | 20 to 21 Dec | All 8 demo cases work end to end in the app | G7 |
| L8 | Hardening and freeze | 22 Dec | Buffer, security, clean-install test, release candidate | G8 |
| L9 | Exhaustive testing and Expo | 23 to 24 Dec | Edge cases, rehearsals, final tag, Expo | G9 |

## 5. Level details

### L0. Foundations (15 Dec)

**Objective:** nothing can block the build afterwards.

- API access: allow the Anthropic API host on this session's network, store the key through the secure credential form (never in chat, never in git), make one successful test call, record the model names and prices.
- Choose models: one stronger model for the Planner and Explainer, one cheaper model for classification and extraction checks. Set the cost cap per run and per day (closes the open decision on skill 48).
- Design v2 in `docs/architecture.md`: agent graph, one event schema, one state machine for a case (new, analysing, waiting for approval, approved, rejected, handed over, failed), tool registry, API endpoints, UI wireframes.
- Close the open decisions list (section 12) and write the answers in the decisions log.
- Set up tracking: this plan's checklist (section 7) copied to a tracking board; branch per level; pull request per level; git tags at each gate.
- Baseline: `pytest` green, tag `v0.2-engine`.

**Done check (G0):** one live API call succeeds from the project; `.env` is git-ignored and a secret scan of the repo is clean; architecture v2 and wireframes are committed; the open decisions are closed; baseline tag exists.

### L1. Engine gaps (15 to 16 Dec)

**Objective:** every skill that is pure code is finished, so agents only need the AI parts.

- Skill 09 (month-by-month schedule): confirm what is planned versus built, finish and test it, because the UI charts need it.
- Skill 19 (refinance alert): the code half (trigger and de-duplication, with the "repeat only if the saving grows by more than 20%" rule).
- Skills 04 and 41 as code: the data shapes and state changes for "confirm details" and "approve, change or reject" (the UI and agents use them).
- Charts data: functions that return ready-to-plot series (balance over time, interest against principal, break-even curve, scenario comparison).
- DC06: resolve (section 12). The default is to keep dataset v1 frozen and change the story, not the data.
- Update the skill map and test report so every skill with code still has its own tests.

**Done check (G1):** all 49 skills are either "code exists and passes alone" or "AI step with its function contract written"; `pytest` and `scripts/test_each_skill.py` pass; DC06 decision recorded.

### L2. Agent runtime (16 to 17 Dec)

**Objective:** one safe way for an AI agent to call the engine, with every safety rule built in once.

- LLM client wrapper with timeouts, retries (3 tries), cost cap, token and cost logging, and a **fake client** that replays recorded or scripted answers, so all agent tests run without the internet and are deterministic.
- Tool registry: each engine function exposed with a strict input schema and a strict output schema; the agent cannot call anything else.
- Skill loader: the agent reads each skill's short header first and the full steps only when needed.
- Guards wired in: personal data masked before any model call; every upload screened for hidden instructions; every explanation checked by the number checker; any failure hands over to a person with a saved checkpoint.
- Structured run log for every step (who, what, inputs, outputs, cost, time).

**Done check (G2):** a test agent answers a question by calling two engine tools; the fake client makes the same test pass offline; the cost cap stops a run in a test; a planted hidden instruction in a test document is stopped; masking is proven by a test that inspects what the model call received.

### L3. Document Reader (16 to 18 Dec, parallel)

**Objective:** a PDF sanction letter becomes confirmed loan details.

- **Dataset v1.1** (decision D-012): text-based PDF sanction letters for the 58 loans that have a `sanction_letter_id` (the 8 demo loans and 50 others), generated from the data with a fixed seed, no v1 file changed, with checksums and tests. Add deliberately difficult letters: a missing field, a rate that contradicts the table, a lender in the wrong layer, mixed number formats (lakh and crore), two loans in one letter, and letters with hidden instructions.
- Extractor: PDF to text, personal data masked, the model extracts the loan terms into a fixed schema, skill 03 validates ranges (0 to 36%, days 1 to 28, and so on), the person confirms (skill 04). Nothing the reader extracts can recommend or decide.
- Accuracy test: field-by-field match against the data for all 58 letters, with a target of at least 95% of fields and 100% of the money and rate fields after confirmation.

**Done check (G3):** 58 letters plus the adversarial set processed; accuracy targets met; every injection letter stopped; a missing or contradictory field always ends in "ask the person", never a guess.

### L4. The agents (17 to 19 Dec)

**Objective:** each of the four reasoning agents works alone, with tests, before they are joined.

| Agent | Skills it uses | Output | Done check |
|---|---|---|---|
| Scenario | 29, 30, 31 | A scenario set for the event, run through the engine, side by side | The set follows the agreed standard; no number is produced by the model |
| Planner | 14, 28, 21 to 27, 49 | One recommended plan with reasons | For each demo case the recommendation matches the engine's own ranking |
| Refinance Monitor | 15 to 20, 32 to 36 | An alert or a "stay" decision with break-even and margin check | DC01 switches, DC02 stays, DC06 is explained correctly |
| Explainer | 39, 40 | A plain-language explanation | 100% of numbers pass the number checker; a made-up number is rejected and regenerated, then handed over after the retry limit |

Each agent has: a written role card (what it may and may not do), tests with the fake client, and a small set of live-model checks run by hand and recorded.

**Done check (G4):** all four agents pass their tests offline, and the recorded live-model checks agree with the engine on the 8 demo cases.

### L5. Orchestration and human approval (19 Dec)

**Objective:** one event goes in, one approved decision comes out, and nothing is lost on failure.

- Orchestrator: event arrives (rate change, income change, bonus, new offer, uploaded letter), the Planner or Monitor chooses calculations, Scenario runs them, Planner recommends, Explainer explains, number check, approval request.
- Approval state machine: approve, change, reject; every outcome recorded (skill 42); an approved plan saved as the new baseline (skill 43).
- Checkpoints: a case can be stopped at any step and resumed.
- Hand-over: every failure ends in a visible hand-over to a person, never a silent guess; the default is to do nothing.
- Nothing can move money, apply for, sign or switch a loan.

**Done check (G5):** a scripted event runs through every agent and stops at approval; killing the process mid-run and resuming gives the same result; an injected failure at each step ends in hand-over with a checkpoint.

### L6. Backend and user interface (18 to 21 Dec, parallel)

**Objective:** an impressive, reliable interface that shows what the agents are doing.

Backend: FastAPI with endpoints for borrowers, loans, offers, events, cases, approval, uploads and a live stream of the agents' steps; local storage of cases and decisions; the API key only on the server.

Screens:

1. **Portfolio home:** pick a borrower; all loans, balances, EMI burden and warnings.
2. **Loan detail:** balance, interest against principal and the tenure chart, current rate and its source (benchmark plus spread).
3. **Event simulator:** buttons for a repo rate rise or cut, income drop or rise, a bonus, and a new market offer; each starts a case.
4. **Live agent trace:** a timeline showing each agent, the tool it called, the engine result and the cost, as it happens.
5. **Scenario comparison:** the scenarios side by side, with charts.
6. **Refinance view:** switching costs line by line, monthly saving, the break-even curve and the margin check.
7. **Explanation panel:** plain-language text with each number marked as verified by the engine, and the assumptions shown (for example the assumed investment return).
8. **Approval bar:** Approve, Change, Reject, with a confirmation and a record.
9. **Upload a letter (PDF):** extraction, the confirm-the-details screen and the warnings.
10. **Rules panel:** which RBI rule applied and its verification status (R8 shown as "secondary sources only").
11. **Hand-over and error states:** clear messages, never a blank screen.
12. **Disclaimer and privacy note** on every page.

Quality bars: loads in under 3 seconds; works on the Expo laptop and on a second device; large readable fonts for an audience at a distance; a demo mode that skips ahead if the network is slow; no console errors.

**Done check (G6):** every screen works with the fake client (offline) and with the live model; layout checked at two screen sizes; no personal data visible in any screen or log.

### L7. Integration and demo cases (20 to 21 Dec)

**Objective:** the 8 demo cases, end to end, in the app.

| Case | What the demo must show | Expected result |
|---|---|---|
| DC01 | Switch lenders | Switching pays; early break-even |
| DC02 | Do not switch | Stay; saving never covers the costs |
| DC03 | Expensive prepayment on a fixed loan | The charge is shown; the cost is clear |
| DC04 | Bonus: prepay or invest | Side by side, assumption shown, person decides |
| DC05 | Tenure stretched after a rate hike | Real months left (171, not 162), options |
| DC06 | Low headline rate | Handled per the decision in L1 |
| DC07 | Several loans | Personal loan first (15.65% a year), then home, then car |
| DC08 | Business loan | Charges and lock-in flagged as breaking R5 |

Plus: a batch run of the Monitor across all 1,000 borrowers (no crash, no unexplained alert, runtime recorded), and the demo script written from the cases.

**Done check (G7):** all 8 cases pass end to end with the live model and with the fake client; the batch run is clean; the demo script runs start to finish in 8 minutes or less.

### L8. Hardening and freeze (22 Dec)

**Objective:** the build is closed, safe and reproducible.

- Catch up anything that slipped (this is the buffer day).
- Security review and secret scan; prompt-injection review; confirm masking everywhere.
- Fresh-clone test on a clean machine: clone, install, set up the key, run, from the README only.
- Full regression: all tests, per-skill runs, dataset checksums, letters checksums.
- Documentation: README status, architecture final, decisions log, a project-evolution entry for each level, the skill test report.
- Tag `rc1` at 18:00. Feature freeze.

**Done check (G8):** all of the above pass; `rc1` exists; the list of known bugs is written and ranked.

### L9. Exhaustive testing and Expo (23 and 24 Dec)

See sections 6 (daily schedule), 9 (new features) and 10 (Expo kit and backups).

## 6. Day-by-day schedule

Each day ends with an end-of-day check (EOD) and a hand-over note in the tracking board listing what is done, what slipped and what moves.

### Tue 15 Dec: L0 and start of L1

| Who | Task |
|---|---|
| J | API access: network allowance, key through the secure form, one live call, models and cost cap chosen |
| P | Read the code map; write UI wireframes for the 12 screens; list demo cases against screens |
| C | Run baseline, tag `v0.2-engine`; draft architecture v2 for review |
| J + P | Close open decisions (section 12); agree the owner split; set up the tracking board and branches |
| J | Skill 09 and charts-data functions with tests (start) |

EOD: G0 passed; baseline tag; wireframes committed.

### Wed 16 Dec: finish L1, start L2 and L3

| Who | Task |
|---|---|
| J | Finish L1 (skills 04, 09, 19, 41 as code); DC06 resolved; pass G1 by noon |
| J | LLM client, fake client, cost cap and logging (L2) |
| P | Dataset v1.1 generator: PDF letters for 58 loans, fixed seed, checksums, tests (L3) |
| P | Frontend project set up, design system (colours, fonts, chart style) agreed |
| C | Tool registry with schemas for every engine function; skill loader |

EOD: G1 passed; fake client works; first 20 letters generate.

### Thu 17 Dec: finish L2, L3 extraction, start L4

| Who | Task |
|---|---|
| J | Wire the guards into the runtime; pass G2 by noon |
| J | Scenario agent and Planner role cards and first versions |
| P | Finish letters, including the difficult and adversarial set; PDF text extraction; extractor with masking and skill 03 validation |
| C | Accuracy test harness for the letters; agent test harness using the fake client |

EOD: G2 passed; all letters generated; extractor runs on the first 20.

### Fri 18 Dec: L3 finish, L4 continues, L6 starts

| Who | Task |
|---|---|
| P | Accuracy run on all letters; fix; pass G3 by 15:00; then the "confirm the details" and upload screens |
| J | Planner and Refinance Monitor finished with tests |
| C | Explainer and number-check loop (rejection and regeneration), role cards for all agents |
| J | Backend skeleton: endpoints, case storage, streaming of steps |

EOD: G3 passed; Planner and Monitor passing offline.

### Sat 19 Dec: finish L4, L5

| Who | Task |
|---|---|
| J | Orchestrator, approval state machine, checkpoint and resume, hand-over paths (L5) |
| J + C | G4 and G5 checks (all four agents offline; scripted event to approval; kill and resume; failure injection) |
| P | Screens 1 to 3 (portfolio, loan detail, event simulator) with live backend data |
| C | Recorded live-model checks on the 8 demo cases, saved as fixtures |

EOD: G4 and G5 passed; scripted event reaches the approval screen.

### Sun 20 Dec: L6 core, L7 starts

| Who | Task |
|---|---|
| P | Screens 4 to 8 (agent trace, scenarios, refinance, explanation, approval) |
| J | End-to-end runs of DC01 to DC04 through the app; fix agent or backend issues |
| C | Edge-case unit tests written for each agent (section 9 matrix, part 1) |

EOD: DC01 to DC04 pass in the app.

### Mon 21 Dec: L6 finish, L7 finish (target code complete)

| Who | Task |
|---|---|
| P | Screens 9 to 12 (upload, rules panel, error states, disclaimer); polish; two screen sizes |
| J | DC05 to DC08 end to end; batch run over 1,000 borrowers; performance check |
| C | Demo script draft; full regression run; fix list ranked |
| J + P | G6 and G7 at 20:00; the "code complete" call at 23:00 |

EOD: G6 and G7 passed, or the slip is written down and section 8 applies.

### Tue 22 Dec: L8 (buffer day, hard deadline 18:00)

| Time | Task |
|---|---|
| Morning | Catch-up on anything slipped; fix the ranked bug list; no new features |
| Midday | Security and secret scan; fresh-clone test on a clean machine; documentation updated |
| Afternoon | Full regression; record the backup demo video; start Expo kit (section 10) |
| 18:00 | Tag `rc1`; feature freeze; known-bugs list written |
| Evening | Rest; read the Q&A sheet |

EOD: G8 passed.

### Wed 23 Dec: L9 exhaustive testing

| Time | Who | Task |
|---|---|---|
| Morning | J + C | Edge-case matrix run (section 9), all rows; log every failure as a bug |
| Morning | P | UI test: every screen, every button, both screen sizes, a second browser, slow-network and offline modes |
| Midday | J + P | Chaos tests: API key invalid, API down, slow API, cost cap hit, corrupt PDF, empty database, restart mid-run |
| Afternoon | All | Fix the bugs found, severity first; re-run the affected tests and the full regression after each fix |
| Afternoon | P + J | Rehearsal 1 and 2 of the demo (timed); fix script problems |
| Afternoon | All | New features only if section 9's conditions are met, time-boxed |
| 18:00 | All | Rehearsal 3; the last bug fixes |
| 20:00 | J | Tag `v1.0`; final freeze; copy the Expo kit to the backups |

EOD: `v1.0` tagged; zero open severity-1 or severity-2 bugs; backups verified.

### Thu 24 Dec: Expo

| Time | Task |
|---|---|
| Early | Charge everything; pull `v1.0` on the Expo laptop; run the smoke test (section 10); check the internet at the venue |
| Setup | Start the app; load the demo borrower; open the backup video in a second window; keep the printed one-pager ready |
| During | Run the demo script; if anything fails, switch to the fallback in section 10 without apologising or explaining at length |
| After | Collect feedback and contacts; commit nothing except notes |

## 7. Master checklist

Tick each item in the tracking board. An item is only ticked when its check passes, not when the work is "mostly done".

### Engineering
- [ ] API key stored safely; secret scan clean; `.env.example` present
- [ ] LLM client with timeout, retry, cost cap, logging; fake client
- [ ] Tool registry with strict schemas for every engine function
- [ ] Skills 09 and 19 and the code parts of 04 and 41 finished
- [ ] Charts-data functions for the UI
- [ ] Dataset v1.1 PDF letters generated, checksummed, tested
- [ ] Document Reader: extract, validate, confirm
- [ ] Scenario, Planner, Refinance Monitor, Explainer agents with role cards
- [ ] Orchestrator, approval state machine, checkpoints, hand-over
- [ ] Backend endpoints and live streaming
- [ ] All 12 screens
- [ ] Rules panel showing each rule's verification status
- [ ] Case and decision storage

### Safety and trust
- [ ] Personal data masked before every model call (proven by test)
- [ ] Hidden instructions in uploads stopped
- [ ] Every number in every explanation checked against the engine
- [ ] Nothing can move money, apply for or switch a loan
- [ ] Every failure ends in a hand-over; the default is to do nothing
- [ ] Assumptions (for example the investment return) always shown
- [ ] Disclaimer on every page

### Testing
- [ ] All unit tests and per-skill tests pass
- [ ] Agent tests pass offline with the fake client
- [ ] Recorded live-model checks agree with the engine
- [ ] Letter accuracy targets met; injection set stopped
- [ ] 8 demo cases pass end to end
- [ ] Batch run across 1,000 borrowers clean
- [ ] Edge-case matrix (section 9) all rows run
- [ ] Chaos tests run
- [ ] UI tested on two screen sizes and a second browser
- [ ] Fresh-clone install test passes
- [ ] Dataset v1 and v1.1 checksums match

### Documentation
- [ ] README status and getting started updated
- [ ] Architecture v2 final
- [ ] Decisions log up to date (D-032 onward)
- [ ] A project-evolution entry for each level
- [ ] Skill test report regenerated
- [ ] Demo script and Q&A sheet
- [ ] Known limitations written honestly (section 11)

### Expo and backups
- [ ] Slides updated with the working demo and the results
- [ ] Backup demo video (full run)
- [ ] Recorded-run mode (the app replays a saved run with no internet)
- [ ] `v1.0` zip on two USB drives and in cloud storage
- [ ] Second laptop with the app installed and tested
- [ ] Printed one-pager; business-card-sized QR link to the repository
- [ ] Chargers, extension cord, phone hotspot, HDMI/USB-C adapter
- [ ] The API key available on the day without being shown on screen

## 8. Buffer and contingency

### Buffers built in
- The last hour of every day is unplanned.
- 21 Dec is the target code-complete time; 22 Dec is a full buffer day.
- The Planner and Monitor are built before the UI polish, because a plain interface on working agents beats a beautiful one on broken agents.

### If a gate fails
Rules for the whole plan:

1. A gate that fails by **up to half a day**: absorb it in the next day's unplanned hour and the first morning hours; do not start the next level's non-parallel work until it passes.
2. A gate that fails by **more than half a day**: apply the cut list below in order until the schedule is whole again, and write the cut in the decisions log.
3. Anything still failing at **22 Dec 18:00**: it is cut. Nothing half-built enters the release candidate.

### Cut list (cut from the top; never cut anything below the line)

| Order | Cut | Effect |
|---|---|---|
| 1 | New features planned for 23 Dec | None on the demo |
| 2 | Screens 10 (rules panel) and 12 as separate pages; fold them into the explanation panel | Same information, less polish |
| 3 | Batch run over all 1,000 borrowers: run over 100 instead | Smaller proof |
| 4 | Charts beyond balance, break-even and scenarios | Fewer visuals |
| 5 | Live upload of a letter in the demo: show a pre-extracted letter | Reader still built and tested |
| 6 | Streaming of the agent trace: show it after the run | Less dramatic |
| 7 | DC06 and DC08 as live cases: show from the recorded run | Cases still pass tests |
| | **Never cut:** the engine and rules, privacy masking, the number checker, human approval, hand-over, the 8 cases in at least recorded form, the backups, the fresh-clone test |

### Contingencies
- **API down or key fails:** switch to recorded-run mode; the app replays saved runs and says so on screen.
- **Slow venue network:** demo mode (pre-fetched answers); keep a phone hotspot.
- **Model gives a wrong number:** the number checker rejects it; after 3 tries the case is handed over; this is a feature worth showing.
- **One of us is unavailable:** the other takes the whole schedule for that day, starting from the cut list; the owner split is a proposal, not a dependency.
- **Laptop fails on the day:** second laptop, then the video.
- **Cost cap hit during rehearsals:** raise the daily cap once, record why in the decisions log.

## 9. Testing plan and edge cases

### Test layers
1. Unit tests for the engine, rules and guards (310 now, growing).
2. Per-skill runs (`scripts/test_each_skill.py`).
3. Agent tests with the fake client (deterministic, offline).
4. Recorded live-model checks against the engine's answers.
5. End-to-end tests for the 8 demo cases.
6. Adversarial and chaos tests.
7. UI tests by hand against a written checklist.
8. Fresh-clone install test and full regression before each tag.

### Edge-case matrix (every row must be run on 23 Dec; most are written earlier)

| Area | Edge cases |
|---|---|
| Loan data | zero rate; very high rate (36%); rate above 36% rejected; one-month tenure; 30-year tenure; balance almost zero; loan already closed; sanction day 29 to 31 refused; negative or blank fields; two loans at once |
| Rates | repo rate cut and rise; no change; several changes before one reset; MCLR loan; reference-rate loan; fixed loan; reset falling inside the current EMI period (DC05) |
| Income and EMI | income falls to zero; EMI above 60% of income (the 9 stretched borrowers); EMI too small to repay (negative amortisation); raise EMI to the minimum |
| Prepayment | prepaying the whole balance; amount larger than the balance; just under the closing amount; charge allowed or banned by rule; lock-in ending today |
| Refinancing | teaser offer (DC06); loan almost finished; break-even after the loan ends; same lender repricing with unknown fee; no better offer exists; fees capped by a minimum or maximum |
| Rules | each of R1 to R8 triggered and not triggered; business loan before and after 1 January 2026; each NBFC layer; R8 flagged as unverified when it changes the answer |
| Documents | missing field; contradictory field; lakh and crore formats; two loans in a letter; corrupt PDF; empty PDF; very long PDF; hidden instructions; personal data in the text; a scanned letter (photo, scanned PDF, several pages) read by OCR, and a blank or unreadable picture handed over (D-059) |
| Agents | model returns an invented number; returns text instead of the schema; times out; asks for a tool that does not exist; asks for a tool with bad inputs; loops; exceeds the cost cap |
| Approval | approve, change, reject; approve twice; refresh in the middle; two cases for one borrower at once |
| System | restart mid-run and resume; disk full; invalid key; no internet; a very slow response; 1,000 borrowers in a batch |
| Privacy | a name or address in a free-text field reaches neither the model nor the logs |
| UI | small and large screens; long names; empty states; very large numbers (crores); slow network; browser refresh; second browser |

### Severity rules
- **Severity 1:** wrong number, crash in a demo case, privacy leak, a recommendation without approval. Blocks the release.
- **Severity 2:** a demo case works but the explanation or screen is wrong. Must be fixed by 20:00 on 23 Dec.
- **Severity 3:** cosmetic. Fixed if time allows; otherwise listed as a known limitation.

### New features on 23 Dec (only if all conditions hold)
Conditions: the whole matrix has been run; no open severity-1 or severity-2 bugs; it is before 15:00; the feature is time-boxed to 2 hours; it has tests; it can be switched off. Candidates in priority order:

1. Downloadable PDF report of a decision, with the numbers and the assumptions.
2. What-if sliders (rate, tenure, prepayment amount) with live engine results.
3. Whole-portfolio view with a combined prepayment order across a borrower's loans.
4. Explanations in Hindi and Gujarati, still checked by the number checker.

Scanned letters are read by OCR on the borrower's computer since 20 Dec (D-059, superseding D-034); handwritten letters stay a future update.

## 10. Expo plan, kit and backups

### Demo script (8 minutes, rehearsed three times)
1. The problem, in 30 seconds, with the one number from the presentation.
2. Pick a borrower; show the loan and the real rate story (repo plus spread).
3. Press the event simulator: a repo rate rise. Watch the agents work in the live trace; show the options; show the explanation with the verified numbers; **approve**.
4. DC01 versus DC02: one switch that pays, one that does not.
5. Upload a PDF sanction letter; show extraction and the confirm step; show a planted hidden instruction being stopped.
6. DC07 or DC08 as the closing case (rules in action).
7. The safety slide: the AI reasons, code enforces, humans decide; what happens when an agent fails.
8. Questions.

### Backups and fallbacks
- Git tags `rc1` and `v1.0`; the repository on GitHub; a zip on two USB drives and in cloud storage.
- Recorded-run mode inside the app (no internet needed) and a full video of a clean run.
- A second laptop with the app installed and tested.
- A phone hotspot; screenshots of every screen in the slides.
- The slides as a PDF and printed.

### Smoke test (run first thing on 24 Dec, takes 5 minutes)
- `pytest` passes; the app starts; one live agent call works; the offline recorded run works; one PDF letter extracts; one approval is recorded; the key is not visible on screen.

### Q&A sheet (prepare on 22 and 23 Dec)
Why synthetic data; how it is different from the lender apps; why the AI never does arithmetic; how you know a number is right; what happens when the model is wrong; how personal data is protected; what the rules are and how they were verified; what is not verified yet (GST); who would pay; what is next (scanned letters, real lender data, mobile app).

## 11. Known limitations to state honestly
- Synthetic data only; no live lender rates.
- GST at 18% rests on secondary sources until an official notice is checked.
- NBFC layers for the made-up lenders are the group's proposal.
- Dates limited to days 1 to 28.
- Scanned letters are read by OCR and measured on pictures made in code; real phone photos (shadows, folds, stamps) are harder, and handwriting is not read.
- Educational project, not financial advice.

## 12. Open decisions to close on 15 Dec

| Decision | Proposed answer |
|---|---|
| Owner split | J: runtime, agents, orchestration, backend. P: letters, Document Reader, UI, Expo kit. C: pairs on both, tests and reviews. |
| Models | One stronger model for Planner and Explainer; one cheaper model for extraction and classification checks |
| Cost cap | A per-run and a per-day cap set from the real prices on 15 Dec |
| DC06 | Keep dataset v1 frozen; change the story: the teaser is cheapest on total cost, but show its high fee and that the discount rests on the teaser terms |
| Streaming | Server-sent events for the live agent trace |
| Frontend | Single-page app served by the backend; libraries bundled locally so it works without a content-delivery network |
| Storage | Local SQLite file for cases and decisions |
| Languages | English only for the Expo build; Hindi and Gujarati only as a 23 Dec feature |

## 13. Change record
Every change to this plan is a new entry in `project-evolution/` and, where it is a choice, a line in the decisions log.
