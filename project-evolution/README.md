# Project evolution

This folder records every upgrade and change to LoanPilot, in the order they happened. At the end of the course it becomes the showcase of how the project grew.

## Milestones

| Day | Date | Milestone | Entry |
|---|---|---|---|
| 1 | 11 Dec 2026 | Final idea chosen: LoanPilot. Repository set up. | [001](001-final-idea-and-repo-setup.md) |
| 1 | 11 Dec 2026 | Synthetic dataset designed: data dictionary and demo cases. | [002](002-synthetic-data-design.md) |
| 1 | 11 Dec 2026 | Synthetic dataset v1 generated, tested and frozen: 1,000 borrowers, 1,483 loans. | [003](003-synthetic-dataset-v1.md) |
| 2 | 12 Dec 2026 | 49 agent skills written; engine, rule checks and guards built for 42 of them, each tested on its own (310 tests). Rules verified against RBI. Two independent reviews, 40 findings fixed. | [005](005-agent-skills.md) |
| 5 | 15 Dec 2026 | First agent built: the Document Reader, with the spec-driven procedure, 60 sample letters, a confirmation screen and a Roast Room verdict. 474 tests. | [006](006-document-reader-agent.md) |
| 6 | 16 Dec 2026 | Foundations (cases, routing, chart data), 25 tools offered through MCP, safety layers; two independent reviews, all findings fixed. 702 tests. | [007](007-agent-foundations.md), [008](008-mcp-and-tool-safety.md) |

## All entries

| # | Date | Change |
|---|---|---|
| 001 | 11 Dec 2026 (Day 1) | [Final idea chosen and repository set up](001-final-idea-and-repo-setup.md) |
| 002 | 11 Dec 2026 (Day 1) | [Synthetic dataset designed](002-synthetic-data-design.md) |
| 003 | 11 Dec 2026 (Day 1) | [Synthetic dataset v1 generated](003-synthetic-dataset-v1.md) |
| 004 | 11 Dec 2026 (Day 1) | [Group confirmations on the dataset](004-group-confirmations.md) |
| 005 | 12 Dec 2026 (Day 2) | [Agent skills written and the engine built](005-agent-skills.md) |
| 006 | 15 Dec 2026 (Day 5) | [The Document Reader agent, built with the spec-driven procedure](006-document-reader-agent.md) |
| 007 | 16 Dec 2026 (Day 6) | [Foundations for agents 2 to 5: charts, cases, routing, tools, role cards](007-agent-foundations.md) |
| 008 | 16 Dec 2026 (Day 6) | [MCP server and tool-safety layers](008-mcp-and-tool-safety.md) |
| 009 | 16 Dec 2026 (Day 6) | [Evidence and records added](009-evidence-and-records.md) |
| 010 | 16 Dec 2026 (Day 6) | [Documentation organised into Products, Design, Architecture, Engineering, Planning and decisions](010-documentation-structure.md) |
| 011 | 18 Dec 2026 (Day 8) | [The Scenario agent](011-scenario-agent.md) |
| 012 | 18 Dec 2026 (Day 8) | [The Planner agent](012-planner-agent.md) |
| 013 | 18 Dec 2026 (Day 8) | [One structure for every agent, and independent reviews of Scenario and Planner](013-agent-structure-and-reviews.md) |
| 014 | 18 Dec 2026 (Day 8) | [The Refinance Monitor agent](014-refinance-monitor-agent.md) |
| 015 | 18 Dec 2026 (Day 8) | [The Explainer agent](015-explainer-agent.md) |
| 016 | 19 Dec 2026 (Day 9) | [The orchestrator and the backend](016-orchestrator-and-backend.md) |
| 017 | 19 Dec 2026 (Day 9) | [Hardening and recovery: the store, case ids and cut-off cases](017-hardening-and-recovery.md) |
| 018 | 19 Dec 2026 (Day 9) | [Screens 1 to 3: portfolio, loan detail, event simulator](018-screens-1-to-3.md) |
| 019 | 19 Dec 2026 (Day 9) | [Rupees only, everywhere](019-rupees-only.md) |
| 020 | 19 Dec 2026 (Day 9) | [The orchestrator saves what screens 4 to 8 will show](020-orchestrator-saves-case-data.md) |
| 021 | 19 Dec 2026 (Day 9) | [Screens 4 to 8: trace, scenarios, refinance, explanation, approval](021-screens-4-to-8.md) |
| 022 | 19 Dec 2026 (Day 9) | [The eight demo cases end to end, and the rules panel](022-demo-cases-and-rules-panel.md) |
| 023 | 20 Dec 2026 (Day 10) | [Real prices and caps, screen 12, the estimate label and the batch run](023-prices-caps-screen-12-batch-run.md) |
| 024 | 20 Dec 2026 (Day 10) | [The master rule book for the AI and the agents (written, not yet implemented)](024-agent-rulebook.md) |
| 025 | 20 Dec 2026 (Day 10) | [Scanned letters read by OCR](025-scanned-letters-ocr.md) |
| 026 | 20 Dec 2026 (Day 10) | [The news search engine inside the Refinance Monitor](026-news-search-engine.md) |
| 027 | 20 Dec 2026 (Day 10) | [Expo material: slides, one-pager, demo script, Q&A sheet, known bugs](027-expo-material.md) |
| 028 | 21 Dec 2026 (Day 11) | [The live AI on the hosted site: pause at the daily limit, the sign-in lock, the demo tour](028-live-ai-pause-sign-in-tour.md) |
| 029 | 22 Dec 2026 (Day 12) | [The news search engine: an article looking back is not a new move, and it remembers what it read](029-news-looking-back-and-memory.md) |
| 030 | 22 Dec 2026 (Day 12) | [Your own sphere, Google sign-in, a catchier landing page and the new wording](030-account-sphere-wording-google.md) |
| 031 | 22 Dec 2026 (Day 12) | [Reading sanction letters of any layout](031-reading-letters-of-any-layout.md) |
| 032 | 22 Dec 2026 (Day 12) | [LoanPilot Help: a help chat for signed-in people](032-loanpilot-help.md) |
| 033 | 23 Dec 2026 (Day 13) | [Hardening: edge cases, failure drills and two reviews](033-hardening-and-reviews.md) |
| 034 | 23 Dec 2026 (Day 13) | [The course deck on agent security: six points added](034-agent-security-deck.md) |
| 035 | 23 Dec 2026 (Day 13) | [Seven security ideas: hidden text, reworded orders, limits, alerts](035-seven-security-ideas.md) |
| 036 | 23 Dec 2026 (Day 13) | [The wireframes redrawn to match the live website](036-wireframes-as-built.md) |
| 037 | 23 Dec 2026 (Day 13) | [A person's own letter is shown, not refused](037-your-own-letter.md) |
| 038 | 24 Dec 2026 (Day 14) | [Your own loans, and a demo of its own](038-your-own-loans.md) |

The reasons behind each big choice are in the [decisions log](decisions.md).

## How this folder is organised

```
project-evolution/
  README.md                 this index: milestones and all entries
  decisions.md              decisions log: each big choice and why
  001-short-name.md         one file per change, numbered in order
  002-short-name.md
  assets/
    001-short-name/         screenshots and images for entry 001
    002-short-name/         screenshots and images for entry 002
```

## Rules

- One entry per change, numbered in order. A new entry is added with every pull request.
- Every entry uses the template below.
- Images go in `assets/<entry>/`. Keep them small: PNG or JPG, at most 1600 pixels wide and about 300 KB each.
- The milestones table lists only the major steps. The entries table lists everything.
- Every big decision is added to the [decisions log](decisions.md).

## Entry template

```markdown
# NNN. Title

**Date and day:** DD Month YYYY, Day N
**Pull request:** link

## What changed

## Why

## How to reproduce

## Result
```
