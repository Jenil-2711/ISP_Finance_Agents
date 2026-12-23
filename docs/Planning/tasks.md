# Tasks

Owner and status of each task, from the [progress tracker](../progress-tracker.md) and the [master plan](../plan.md). **Owner:** by decision D-040 (16 Dec 2026) **Jenil owns every item** of the remaining plan, with no split with Jay; Claude builds and tests alongside. (The plan's earlier owner split was a proposal: J runtime, agents, orchestration, backend; P letters, Document Reader, UI, Expo kit.)

Status key: `[x]` done and checked · `[~]` partly done · `[ ]` not started. Last updated 23 Dec 2026. The day-by-day list is kept in the [progress tracker](../progress-tracker.md); this table is the summary.

## Done

| Area | Task | Status |
|---|---|---|
| Baseline | Repository, README, licence, Python project, project-evolution log | [x] |
| Baseline | Synthetic dataset v1 (1,000 borrowers, 1,483 loans, 16 lenders, 216 offers, 8 demo cases), frozen with checksums | [x] |
| Baseline | Calculation engine; RBI rules R1 to R7 verified, R8 on secondary sources; guards, saved records, checkpoints, retry, hand-over, log, cost cap | [x] |
| Baseline | 49 skills written, 42 with tested code; two independent reviews (40 findings fixed); per-skill test runner; Week 1 presentation | [x] |
| L0 | Baseline test run green; models named in code; `.env.example`; secret scanner | [x] |
| L0 | Architecture v2; wireframes for 12 screens; decisions D-032 to D-040; tracking | [x] |
| L1 | Schedule (skill 09), refinance alert code (skill 19), chart data, case state machine, DC06 decision, skill map | [x] |
| L2 | Model interface and fake client, tool registry, safe run loop, 25 tools, skill loader, routing (D-039) | [x] |
| MCP | MCP server, read-only tools, output gates, least-power tool lists, untrusted-text screening, server card, `.claude/settings.json` | [x] |
| L3 | 60 sample letters (dataset v1.1), difficult and adversarial letters (307 cases), PDF extraction, reader, confirmation flow, scanned images refused (since 20 Dec read by OCR instead, D-060) | [x] |
| L3 | Accuracy: 960 of 960 fields, 307 of 307 difficult letters (scripted reader); confirmation screen with nine screenshots; independent review (10 findings fixed) | [x] |
| L4 | 4.1 Role cards for all five agents | [x] |
| L6 | 6.12 Upload and confirm screen (screen 9); hand-over states for agent 1 | [x] |
| Submission | Spec-driven procedure for agent 1 (19-question grilling, glossary, ADR 0001, prototype A/B/C, spec, 7 tickets, review, look-back); Roast Room verdict GO WITH CONDITIONS, Option B; 500-word reflection; repository organised | [x] |
| Records | Evidence added: reviews, course map, demo case results, MCP demo output, repository map and wireframe source | [x] |

## Remaining

| When | Task | Owner | Status |
|---|---|---|---|
| Thu 17 Dec | 4.2 Scenario agent (skills 29, 30, 31) and tests on the fake client | Jenil (with Claude) | [x] done 18 Dec |
| Thu 17 Dec | 4.3 Planner agent (skills 14, 28, 49) including route choice, and tests | Jenil | [x] done 18 Dec (DC01, DC02, DC06 wait for 4.4) |
| Fri 18 Dec | 4.4 Refinance Monitor agent (skills 15 to 20, 32 to 36) and tests | Jenil | [x] done 18 Dec |
| Fri 18 Dec | 4.5 Explainer agent with the number-check loop (skills 39, 40) | Jenil | [x] done 18 Dec |
| Fri 18 Dec | 6.1 to 6.3 Backend for all agents: endpoints, live stream, SQLite storage | Jenil | [x] done 19 Dec (demo model until the live AI is connected) |
| Sat 19 Dec | 5.1 Orchestrator running the agent-chosen route; 5.2 approval flow and baseline; 5.3 checkpoint and resume; 5.4 hand-over on every failure; 5.5 tests (kill and resume, failure injection) | Jenil | [x] done 19 Dec |
| Sat 19 Dec | Screens 1 to 3 (portfolio, loan detail, event simulator) | Jenil | [x] done 19 Dec |
| Sun 20 Dec | Screens 4 to 8; 7.1 to 7.4 demo cases DC01 to DC04 end to end | Jenil | [x] done 19 Dec |
| Mon 21 Dec | Screens 10 to 12; 7.5 to 7.8 demo cases DC05 to DC08; 7.9 Monitor run over 1,000 borrowers | Jenil | [x] done 19 and 20 Dec |
| Sun 20 Dec | News search engine inside the Refinance Monitor (D-062) | Jenil | [x] live check done 22 Dec (D-069); independent review done 23 Dec, 10 findings fixed (D-075) |
| Mon 21 Dec | 7.10 demo script | Jenil | [x] done 20 Dec |
| Mon 21 Dec | Recorded-run mode decided (D-074); gates G6 and G7 | Jenil | [~] decided; the gates need the live AI |
| Sun 20 Dec | Slides, one-pager, Q&A sheet, known-bugs list, documentation final | Jenil | [x] done 20 Dec (print the slides and one-pager) |
| Tue 22 Dec | Catch-up, security and secret scan, fresh-clone test, full regression, tag `rc1` | Jenil | [~] all done 23 Dec except the tag |
| Tue 22 Dec | Switch answer shown as an estimate | Jenil | [x] done 20 Dec |
| Wed 23 Dec | Edge-case matrix, failure drills, every screen on two sizes, three rehearsals, tag `v1.0` by 20:00 | Jenil | [~] matrix, drills and screens done; rehearsals and tag to do |
| Thu 24 Dec | Expo | Jenil, Jay | [ ] |

## Waiting on the live AI

| Task | Status |
|---|---|
| 0.3 to 0.5, 2.10: one successful live call and the first live test of the runtime | [x] on Gemini, 20 Dec (D-061) |
| 0.6 Real model prices and the cost cap | [x] 20 Dec (D-055) |
| Re-run the Document Reader accuracy report with the live AI | [ ] |
| 4.6 Recorded live-model checks on the 8 demo cases | [ ] |

## Open items to close

| Item | Detail |
|---|---|
| Repo-rate history 2015 to 2024 | Not yet checked against RBI |
| R8 (GST 18%) | Secondary sources only; check a CBIC notification |
| NBFC layers (D-025) | Proposed by Claude; can be changed by the group |
| Typical lender fees | To verify against published terms |
| Research table | Open every yellow-status link; run the same prompt in Gemini Deep Research; ask Gemini Notebook "what does nobody offer yet?" |
| Case storage | Closed: cases are in SQLite, or Postgres on the hosted backend; only the Document Reader's own records are JSON files (`store.py`) |
