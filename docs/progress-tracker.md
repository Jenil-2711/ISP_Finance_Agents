# Progress tracker

Compared with the [master plan](plan.md). Status key: `[x]` done and checked · `[~]` partly done · `[ ]` not started.

Last updated: Wed 16 Dec 2026. Tests: 474 passing. Expo: Thu 24 Dec. Build deadline: Tue 22 Dec, 18:00.

## Where we are

We are on Day 2 of the build plan, and ahead on the Document Reader: it was built first (spec-driven), so L3 is done and L2 is mostly done. We are behind on the L0 and L1 paperwork (architecture v2, wireframes, chart data). Agents 2 to 5, the orchestrator and the full interface are still to do.

| Level | Name | Plan days | Status |
|---|---|---|---|
| Baseline | Data, engine, rules, guards, 49 skills, Week 1 slides | to 14 Dec | Done |
| L0 | Foundations | 15 Dec | Partly done |
| L1 | Engine gaps | 15–16 Dec | Partly done |
| L2 | Agent runtime | 16–17 Dec | Mostly done |
| L3 | Document Reader | 16–18 Dec | **Done** (ahead of plan; measured with the scripted demo reader) |
| L4 | The other four agents | 17–19 Dec | Not started |
| L5 | Orchestration and approval | 19 Dec | Not started |
| L6 | Backend and interface | 18–21 Dec | Started (agent 1's screen only) |
| L7 | Integration and 8 demo cases | 20–21 Dec | Not started |
| L8 | Hardening and freeze | 22 Dec | Not started |
| L9 | Exhaustive testing and Expo | 23–24 Dec | Not started |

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
- [x] 0.1 Baseline test run green
- [x] 0.7 Models named in code (strong: Planner and Explainer; fast: extraction checks)
- [x] 0.12 (mostly) Decisions D-032 to D-037 written in the decisions log
- [x] 0.13 Tracking: this tracker, one pull request per piece of work (PR #9 merged)

## L1 Engine gaps
- [x] 1.1 Month-by-month schedule (skill 09) and 1.2 refinance alert code (skill 19)
- [x] 1.6 Skill map and skill test report kept in step (the repricing change is linked)
- [x] ADR 0001 applied in the engine: a missing fee now stops and asks instead of using zero (supersedes D-024)

## L2 Agent runtime
- [x] 2.1 Model interface with a fake client that records what it was sent
- [x] 2.2 Real Claude client written (not yet tried live)
- [x] 2.3 Tool registry with strict argument checks
- [x] 2.4 Safe run loop: masking, hidden-instruction screen, retry, cost cap, logging, hand-over, step limit, live observer
- [x] 2.5 Runtime tests, offline (19)
- [x] 2.7 Eleven engine tools with schemas, each naming its skill, tested on demo-case data
- [x] 2.11 Dependencies declared in `pyproject.toml`

## L3 Document Reader (agent 1)
- [x] 3.1 Dataset v1.1: 60 sample sanction letters (not 58: the data has 60), with checksums and tests
- [x] 3.2 and 3.3 Difficult and adversarial letters: missing field, two loans, hidden instruction, not a loan, corrupt, empty, scanned (307 cases, built in code)
- [x] 3.5 PDF text extraction; 3.6 reader with masking, screening, citations and the engine's checks
- [x] 3.7 Confirmation flow (edit, check, cancel, confirm; every change recorded)
- [x] 3.8 Accuracy: 960 of 960 fields on 60 letters, 307 of 307 difficult letters (scripted demo reader)
- [x] 3.9 Scanned images refused politely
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

## Wed 16 Dec (today): finish L0 and L1, start L4
- [ ] 1.3 Chart-data functions (balance over time, interest against principal, break-even curve, scenario comparison)
- [ ] 1.4 General case state machine (new, analysing, waiting for approval, approved, changed, rejected, handed over, failed)
- [ ] 1.5 DC06 decision recorded (default: keep dataset v1 frozen, change the story)
- [ ] 2.8 Skill loader; 2.9 test that every tool has a skill and every skill with code has a tool
- [ ] 0.8 `.env.example` and a clean secret scan; 0.2 tag the current state
- [ ] 0.9 Architecture v2 in `docs/architecture.md` (agent graph, events, state machine, API endpoints)
- [ ] 0.10 Wireframes for the 12 screens
- [ ] 0.11 Owner split between Jenil, Jay and Claude
- [ ] 4.1 Role cards for the four agents (the Document Reader's prompt exists)

## Thu 17 Dec: L4
- [ ] 4.2 Scenario agent (skills 29, 30, 31) and tests
- [ ] 4.3 Planner agent (skills 14, 28, 21 to 27, 49) and tests

## Fri 18 Dec: L4 and backend
- [ ] 4.4 Refinance Monitor agent (skills 15 to 20, 32 to 36)
- [ ] 4.5 Explainer agent with the number-check loop (skills 39, 40)
- [ ] 6.1 to 6.3 Backend for all agents: endpoints, live stream of agent steps, SQLite storage
- [ ] Roast Room condition: 5 real, redacted sanction letters read at 90% of fields or better, every figure with a quoted line

## Sat 19 Dec: L5
- [ ] 5.1 Orchestrator: event in, calculations chosen, scenarios run, plan recommended, explained, numbers checked, approval requested
- [ ] 5.2 Approval flow (approve, change, reject) and approved plan saved as baseline
- [ ] 5.3 Checkpoint and resume; 5.4 hand-over on every failure; 5.5 tests (kill and resume, failure injection)
- [ ] Screens 1 to 3 (portfolio, loan detail, event simulator)

## Sun 20 Dec: L6 and L7
- [ ] Screens 4 to 8 (live agent trace, scenarios, refinance view, explanation panel, approval bar)
- [ ] 7.1 to 7.4 Demo cases DC01 to DC04 end to end

## Mon 21 Dec: finish the build (code complete 23:00)
- [ ] Screens 10 to 12 (rules panel, error states, disclaimer on every page); the upload screen joined to the rest
- [ ] 7.5 to 7.8 Demo cases DC05 to DC08
- [ ] 7.9 Monitor run over all 1,000 borrowers; 7.10 demo script (8 minutes or less)

## Tue 22 Dec: buffer, close, freeze (hard deadline 18:00)
- [ ] Catch up on anything that slipped; security and secret scan; fresh-clone install test; full regression
- [ ] Documentation final; backup demo video; tag `rc1`; feature freeze
- [ ] Roast Room conditions: ten conversations (5 borrowers, 5 HR contacts), at least 3 prepayments or signed intents; decide B, reader-only or C
- [ ] The switch answer shown as an estimate to confirm with the bank; a founder reviews every real-letter output before a real borrower sees it

## Wed 23 Dec: exhaustive testing (L9)
- [ ] Full edge-case matrix, failure drills (API down, cost cap, corrupt PDF, restart mid-run), every screen on two sizes
- [ ] Three timed rehearsals; fix bugs, most serious first; optional extras only if clean
- [ ] Tag `v1.0` by 20:00; slides, Q&A sheet, printed one-pager, backups on two USB drives, second laptop

## Thu 24 Dec: Expo

## Needs the live AI connected (cannot be finished on the scripted reader)
- [ ] 0.3 to 0.5, 2.10 One successful live call from the project and the first live test of the runtime
- [ ] 0.6 Real model prices and the cost cap
- [ ] Re-run the Document Reader accuracy report with the live AI
- [ ] 4.6 Recorded live-model checks on the 8 demo cases

## Later, after the Expo
- [ ] Scanned letters; real lender data; the employer pilot
