# Progress tracker

The ordered list of everything in the [master plan](plan.md), with its status. Update it at the end of every day.

Status key: `[x]` done and checked · `[~]` started, not finished · `[ ]` not started · `[!]` blocked

Last updated: Tue 15 Dec 2026, afternoon. Tests: 345 passing.

## Summary

| Level | Name | Days | Status |
|---|---|---|---|
| Baseline | Data, engine, rules, guards, presentation | 11–14 Dec | Done |
| L0 | Foundations | 15 Dec | Plan done; API key blocked |
| L1 | Engine gaps | 15–16 Dec | Mostly already built; 3 items left |
| L2 | Agent runtime | 16–17 Dec | Started early (code and tests written, one item left) |
| L3 | Document Reader | 16–18 Dec | Not started |
| L4 | The agents | 17–19 Dec | Not started |
| L5 | Orchestration and approval | 19 Dec | Not started |
| L6 | Backend and user interface | 18–21 Dec | Not started |
| L7 | Integration and demo cases | 20–21 Dec | Not started |
| L8 | Hardening and freeze | 22 Dec | Not started |
| L9 | Exhaustive testing and Expo | 23–24 Dec | Not started |

## Baseline (done before 15 Dec)

- [x] B1. Repository, README, licence, Python project, project-evolution log
- [x] B2. Synthetic dataset v1 (1,000 borrowers, 1,483 loans, 16 lenders, 216 offers, 8 demo cases), frozen with checksums
- [x] B3. Calculation engine: EMI, schedules (skill 09 included), total cost, offers, re-planning, scenarios, refinancing, watching, loan status
- [x] B4. Rule checks R1 to R7 verified against RBI; R8 (GST 18%) on secondary sources
- [x] B5. Guards: privacy masking, number checker, hidden-instruction screen
- [x] B6. Saved records, checkpoints, retry, hand-over, run log, cost cap
- [x] B7. 49 skills written; 42 with tested code; two independent reviews, 40 findings fixed
- [x] B8. Per-skill test runner and report
- [x] B9. Week 1 presentation (8 slides)
- [x] B10. Master plan written and pushed (`docs/plan.md`)

## L0. Foundations (Tue 15 Dec)

- [x] 0.1 Baseline run: `pytest` green (310 before today's work)
- [ ] 0.2 Tag `v0.2-engine` on the baseline commit
- [!] 0.3 Network: allow the Anthropic API host on the session (needs your approval)
- [!] 0.4 API key entered through the secure credential form (needs your key)
- [ ] 0.5 One successful live model call from the project
- [ ] 0.6 Real model prices entered; cost cap per run and per day chosen (closes the open decision on skill 48)
- [ ] 0.7 Models chosen (strong for Planner and Explainer, cheaper for extraction checks)
- [ ] 0.8 `.env.example` added (the names only); secret scan of the repository clean
- [ ] 0.9 Architecture v2 in `docs/architecture.md`: agent graph, event schema, case state machine, tool registry, API endpoints
- [ ] 0.10 UI wireframes for the 12 screens committed
- [ ] 0.11 Owner split agreed (Jenil, Jay, Claude)
- [ ] 0.12 Open decisions closed and written in the decisions log (D-032 to D-035 are already in the plan)
- [ ] 0.13 Tracking board and branch-per-level set up
- **Gate G0:** 0.2, 0.5, 0.8, 0.9, 0.10, 0.12 done

## L1. Engine gaps (15–16 Dec)

Corrections to the plan: skill 09 (schedule) and the code half of skill 19 are already built and tested, so they are removed from this level.

- [x] 1.1 Skill 09 month-by-month schedule (already built)
- [x] 1.2 Skill 19 code half: `should_alert` (already built)
- [ ] 1.3 Chart-data functions: balance over time, interest against principal, break-even curve, scenario comparison, as ready-to-plot series, with tests
- [ ] 1.4 Case state machine in code (new, analysing, waiting for approval, approved, changed, rejected, handed over, failed), with tests (the code part of skills 04 and 41)
- [ ] 1.5 DC06 decision recorded (default: keep dataset v1 frozen and change the story)
- [ ] 1.6 Skill map and skill test report updated for the new code
- **Gate G1:** 1.3 to 1.6 done; `pytest` and `scripts/test_each_skill.py` pass

## L2. Agent runtime (16–17 Dec)

- [x] 2.1 Model interface with a fake client that records what it was sent (`src/loanpilot/llm.py`)
- [x] 2.2 Real Claude client with timeouts and temporary-error handling (written; **not yet tried with a live call**, waits on 0.3 to 0.5)
- [x] 2.3 Tool registry with strict argument checks (`src/loanpilot/tools.py`)
- [x] 2.4 Runtime loop: masking, hidden-instruction screen, retry, cost cap, logging, hand-over, step limit, live observer (`src/loanpilot/runtime.py`)
- [x] 2.5 Runtime tests, offline: two tools called in one answer; unknown tool refused; bad arguments refused; personal data never reaches the model; hidden instruction stopped; cost cap stops a run; retry then hand-over; endless loop stopped (19 tests, `tests/test_runtime.py`)
- [ ] 2.6 Real price table and model names wired in from 0.6 and 0.7
- [x] 2.7 Engine functions exposed as tools: 11 tools with strict schemas, each naming its skill, tested on real demo-case data (`src/loanpilot/engine_tools.py`, `service.py`, 16 tests)
- [ ] 2.8 Skill loader: the agent reads each skill's header first and the full steps on demand
- [ ] 2.9 Skills and tools linked in the skill map; a test fails if a tool has no skill or a skill with code has no tool
- [ ] 2.10 First live-model test of the runtime (after 0.5)
- [x] 2.11 `anthropic` added to dependencies and `fastapi`, `uvicorn`, `pypdf`, `reportlab` to a `web` extra in `pyproject.toml`
- **Gate G2:** 2.6 to 2.11 done; a live agent answers using two tools; the same test passes offline

## L3. Document Reader (16–18 Dec)

- [ ] 3.1 Dataset v1.1 generator: text-based PDF sanction letters for the 58 loans with a letter id, fixed seed
- [ ] 3.2 Difficult letters: missing field, contradictory rate, lakh and crore formats, two loans in one letter, corrupt PDF, empty PDF, very long PDF, personal data in text
- [ ] 3.3 Adversarial letters: hidden instructions, invisible characters
- [ ] 3.4 Checksums and tests for v1.1; no v1 file changed
- [ ] 3.5 PDF to text extraction
- [ ] 3.6 Extractor: mask, screen, model fills a fixed schema, skill 03 validates ranges
- [ ] 3.7 "Confirm the details" step in code (skill 04)
- [ ] 3.8 Accuracy test over all 58 letters (target: 95% of fields, 100% of money and rate fields after confirmation)
- [ ] 3.9 Scanned images refused with a clear message (future update, D-034)
- **Gate G3:** accuracy targets met; every adversarial letter stopped; a missing or contradictory field always ends in "ask the person"

## L4. The agents (17–19 Dec)

- [ ] 4.1 Role cards for all four agents (what each may and may not do)
- [ ] 4.2 Scenario agent (skills 29, 30, 31) and tests
- [ ] 4.3 Planner agent (skills 14, 28, 21 to 27, 49) and tests
- [ ] 4.4 Refinance Monitor agent (skills 15 to 20, 32 to 36) and tests
- [ ] 4.5 Explainer agent (skill 39) with the number-check loop (skill 40): reject, regenerate, hand over after the retry limit
- [ ] 4.6 Recorded live-model checks on the 8 demo cases, saved as test fixtures
- **Gate G4:** all four agents pass offline; recorded live checks agree with the engine on all 8 demo cases

## L5. Orchestration and approval (19 Dec)

- [ ] 5.1 Orchestrator: event in, calculations chosen, scenarios run, plan recommended, explained, numbers checked, approval requested
- [ ] 5.2 Approval flow: approve, change, reject; each recorded (skill 42); approved plan saved as the new baseline (skill 43)
- [ ] 5.3 Checkpoint and resume at any step
- [ ] 5.4 Hand-over on every failure; default is to do nothing
- [ ] 5.5 Tests: scripted event reaches approval; kill and resume gives the same result; a failure injected at each step ends in hand-over
- **Gate G5:** all of 5.5 passes

## L6. Backend and user interface (18–21 Dec)

- [ ] 6.1 FastAPI backend: borrowers, loans, offers, events, cases, approval, uploads
- [ ] 6.2 Live stream of agent steps (server-sent events)
- [ ] 6.3 Local storage of cases and decisions (SQLite)
- [ ] 6.4 Screen 1: portfolio home
- [ ] 6.5 Screen 2: loan detail with charts
- [ ] 6.6 Screen 3: event simulator
- [ ] 6.7 Screen 4: live agent trace
- [ ] 6.8 Screen 5: scenario comparison
- [ ] 6.9 Screen 6: refinance view with break-even chart
- [ ] 6.10 Screen 7: explanation panel with verified-number marks and assumptions
- [ ] 6.11 Screen 8: approval bar
- [ ] 6.12 Screen 9: upload a PDF letter and confirm the details
- [ ] 6.13 Screen 10: rules panel with verification status
- [ ] 6.14 Screen 11: hand-over and error states
- [ ] 6.15 Screen 12: disclaimer and privacy note on every page
- [ ] 6.16 Libraries bundled locally; two screen sizes checked; no console errors; loads in under 3 seconds
- [ ] 6.17 Demo mode and recorded-run mode (no internet)
- **Gate G6:** every screen works offline (fake client) and live

## L7. Integration and demo cases (20–21 Dec)

- [ ] 7.1 DC01 end to end in the app (switch pays)
- [ ] 7.2 DC02 (do not switch)
- [ ] 7.3 DC03 (expensive prepayment on a fixed loan)
- [ ] 7.4 DC04 (bonus: prepay or invest)
- [ ] 7.5 DC05 (tenure stretched; 171 months left, not 162)
- [ ] 7.6 DC06 (per the L1 decision)
- [ ] 7.7 DC07 (personal loan first, then home, then car)
- [ ] 7.8 DC08 (business loan; charges flagged under R5)
- [ ] 7.9 Batch run of the Refinance Monitor over all 1,000 borrowers; runtime recorded
- [ ] 7.10 Demo script written and timed at 8 minutes or less
- **Gate G7:** all of 7.1 to 7.10 pass, live and offline. **Target code complete: Mon 21 Dec, 23:00**

## L8. Hardening and freeze (Tue 22 Dec; hard deadline 18:00)

- [ ] 8.1 Catch up on anything that slipped
- [ ] 8.2 Security review and secret scan
- [ ] 8.3 Prompt-injection and masking review
- [ ] 8.4 Fresh-clone install test from the README only
- [ ] 8.5 Full regression: all tests, per-skill runs, dataset v1 and v1.1 checksums
- [ ] 8.6 Documentation: README status, architecture final, decisions log, a project-evolution entry for each level, skill test report
- [ ] 8.7 Backup demo video recorded
- [ ] 8.8 Tag `rc1` at 18:00; feature freeze; known-bugs list ranked
- **Gate G8:** all of the above

## L9. Exhaustive testing and Expo (23–24 Dec)

- [ ] 9.1 Edge-case matrix run in full (plan section 9)
- [ ] 9.2 Chaos tests: invalid key, API down, slow API, cost cap hit, corrupt PDF, empty database, restart mid-run
- [ ] 9.3 UI test of every screen and button, two screen sizes, a second browser, slow and offline modes
- [ ] 9.4 Bugs fixed, severity 1 first; full regression after each fix
- [ ] 9.5 Three timed rehearsals
- [ ] 9.6 Optional features, only if the conditions in plan section 9 hold: PDF report, what-if sliders, portfolio view, Hindi and Gujarati
- [ ] 9.7 Tag `v1.0` by 20:00 on 23 Dec; final freeze
- [ ] 9.8 Slides updated; Q&A sheet; printed one-pager
- [ ] 9.9 Backups: zip on two USB drives and in cloud storage; second laptop installed and tested; recorded-run mode checked
- [ ] 9.10 Expo morning: smoke test, then demo
- **Gate G9:** no open severity-1 or severity-2 bugs; backups verified

## What I need from you to unblock

1. Approve allowing the Anthropic API host on this session's network (0.3).
2. Enter the API key through the secure credential form (0.4).
3. Confirm the owner split (0.11) and the DC06 default (1.5).

Everything marked `[ ]` in L0 and L1 that does not need the key can start as soon as you say go.

## Submission (15 Dec 2026)

- [x] Task 1: Matt Pocock procedure for the Document Reader (`Agents/document-reader/`, `GLOSSARY.md`, `docs/adr/`, `Agents/document-reader/reports/retro.md`)
- [x] Task 2: Roast Room (`Agents/document-reader/roast-room/`)
- [x] Task 3: reflection note (`Agents/document-reader/reflection/Reflection-LoanPilot-First-Agent.docx`)
