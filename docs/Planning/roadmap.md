# Roadmap

The plan from 15 December to the Expo on **Thursday 24 December 2026**. The full master plan is [plan.md](../plan.md); status is in [progress-tracker.md](../progress-tracker.md). This page is the day-by-day view. Status as of Wednesday 16 December 2026, evening.

## Fixed dates

| Item | Date | Rule |
|---|---|---|
| Start | Tue 15 Dec | Level 0 starts |
| Target code complete | Mon 21 Dec, 23:00 | All features built and merged |
| Hard build deadline and feature freeze | Tue 22 Dec, 18:00 | Nothing is "still being built" after this; tag `rc1`; only bug fixes. 22 Dec is also the buffer day |
| Exhaustive testing | Wed 23 Dec | Bug fixes, plus new features only if the conditions in plan.md section 9 hold |
| Final freeze | Wed 23 Dec, 20:00 | Tag `v1.0`; nothing changes except configuration |
| **Expo** | **Thu 24 Dec** | Set up, smoke test, demo |

Each day keeps its last hour free as buffer. Working assumption: about 6 to 8 focused hours a day each.

## Levels and gates

The next level does not start until its gate passes, except where marked parallel.

| Level | Name | Days | Objective | Status |
|---|---|---|---|---|
| Baseline | Data, engine, rules, guards, 49 skills, Week 1 slides | to 14 Dec | Foundation | Done |
| L0 | Foundations | 15 Dec | Decisions closed, design v2 written, tracking set up | Done (except live-AI items) |
| L1 | Engine gaps | 15 to 16 Dec | Remaining engine code exists and is tested; DC06 resolved | Done |
| L2 | Agent runtime | 16 to 17 Dec | One safe way for an agent to call the engine | Done (except the first live-AI test) |
| L3 | Document Reader | 16 to 18 Dec (parallel) | A letter becomes confirmed loan details | Done, ahead of plan (scripted demo reader) |
| L4 | The other four agents | 17 to 19 Dec | Scenario, Planner, Refinance Monitor, Explainer work alone | Role cards and Scenario agent done; Planner, Monitor, Explainer not started |
| L5 | Orchestration and approval | 19 Dec | One event flows to a person's approval and can resume | Not started |
| L6 | Backend and interface | 18 to 21 Dec (parallel) | The web app on top of L5 | Started (screen 9 only) |
| L7 | Integration and 8 demo cases | 20 to 21 Dec | All 8 cases end to end in the app | Not started |
| L8 | Hardening and freeze | 22 Dec | Buffer, security, clean-install test, release candidate | Not started |
| L9 | Exhaustive testing and Expo | 23 to 24 Dec | Edge cases, rehearsals, final tag | Not started |

## Day by day

| Day | Plan |
|---|---|
| **Tue 15 Dec** (done) | L0. Decisions D-032 to D-037; Document Reader built first with the spec-driven procedure; letters, reader, confirmation screen, Roast Room |
| **Wed 16 Dec** (done) | L1 finished, L2 built. Chart data, case state machine, routing (D-039), 25 tools, MCP server, safety layers, role cards, architecture v2, wireframes, secret scanner |
| **Thu 17 Dec** | Scenario agent (skills 29, 30, 31) and Planner agent (skills 14, 28, 49) with route choice, tests on the fake client |
| **Fri 18 Dec** | Refinance Monitor (skills 15 to 20, 32 to 36); Explainer with the number-check loop (skills 39, 40); backend endpoints, live stream, SQLite storage; Roast Room condition: 5 real redacted letters read at 90% or better |
| **Sat 19 Dec** | L5: orchestrator, approval flow, approved plan saved as baseline, checkpoint and resume, hand-over on every failure, kill-and-resume and failure-injection tests; screens 1 to 3 |
| **Sun 20 Dec** | Screens 4 to 8 (trace, scenarios, refinance, explanation, approval); demo cases DC01 to DC04 end to end |
| **Mon 21 Dec** | Screens 10 to 12 and the upload screen joined to the rest; DC05 to DC08 (DC06 per D-038); Monitor run over all 1,000 borrowers; demo script of 8 minutes or less; code complete 23:00 |
| **Tue 22 Dec** | Catch up on anything slipped; security and secret scan; fresh-clone install test; full regression; documentation final; backup demo video; tag `rc1` at 18:00; Roast Room conditions (ten conversations, decide B, reader-only or C); known-bugs list |
| **Wed 23 Dec** | Edge-case matrix, chaos tests (API down, cost cap, corrupt PDF, restart mid-run), UI on two sizes, three timed rehearsals, fix bugs by severity, tag `v1.0` by 20:00, Expo kit and backups |
| **Thu 24 Dec** | Smoke test, set up, demo, collect feedback |

## Gates (done checks)

| Gate | Check |
|---|---|
| G0 | One live API call from the project; `.env` ignored and secret scan clean; architecture v2 and wireframes committed; baseline tag |
| G1 | Every skill is "code exists and passes alone" or "AI step with its function contract written"; DC06 recorded |
| G2 | A test agent answers by calling two engine tools; the fake client passes the same test offline; the cost cap stops a run; a planted hidden instruction is stopped; masking proven by inspecting the model call |
| G3 | Letters plus the adversarial set processed; accuracy targets met; every injection letter stopped; a missing field always ends in "ask the person" |
| G4 | All four agents pass offline; recorded live checks agree with the engine on the 8 cases |
| G5 | A scripted event runs through every agent and stops at approval; kill and resume gives the same result; a failure at each step ends in hand-over |
| G6 | Every screen works offline and live; two screen sizes; no personal data visible |
| G7 | All 8 cases pass end to end; batch run clean; demo script runs in 8 minutes or less |
| G8 | Security review, fresh-clone test, full regression, `rc1` exists |
| G9 | `v1.0` tagged; zero open severity-1 or 2 bugs; backups verified |

## If a gate fails

1. Up to half a day: absorb it in the next day's unplanned hour; do not start the next non-parallel work until it passes.
2. More than half a day: apply the cut list in order and record the cut in the decisions log.
3. Still failing at 22 Dec 18:00: it is cut. Nothing half-built enters the release candidate.

Cut list, from the top: new features planned for 23 Dec; screens 10 and 12 as separate pages; batch run over 100 borrowers instead of 1,000; charts beyond balance, break-even and scenarios; live letter upload (show a pre-extracted letter); streaming of the trace (show it after the run); DC06 and DC08 as live cases (show recorded). **Never cut:** the engine and rules, privacy masking, the number checker, human approval, hand-over, the 8 cases in at least recorded form, the backups, the fresh-clone test.

## Needs the live AI connected

Cannot be finished on the scripted reader: one successful live call and the first live test of the runtime; real model prices and the cost cap; re-running the Document Reader accuracy report with the live AI; recorded live-model checks on the 8 demo cases.

## After the Expo

Scanned letters; real lender data; the employer pilot.
