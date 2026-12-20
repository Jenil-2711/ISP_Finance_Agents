# 027. Expo material: slides, one-pager, demo script, Q&A sheet, known bugs

**Date and day:** 20 December 2026, Day 10
**Pull request:** opened from `claude/focused-lamport-u72qzi`

## What changed

- **Slides:** `presentation/LoanPilot_Expo_Presentation.pptx` (and a PDF), the Week 1 deck brought up to date in the same design. The old "week one" slide was replaced by four new slides: what we built, results, the news search engine, and honest limits with what comes next. The agents slide mentions real rate news. Every slide has speaker notes. The Week 1 deck is kept as it was.
- **One-pager:** `presentation/one-pager/LoanPilot-one-pager.pdf`, one A4 page to print, with a QR code to the repository. Source: `one-pager.html`.
- **Demo script** (plan item 7.10): `docs/Planning/demo-script.md`, 8 minutes, with the clicks, what to say and the fallbacks.
- **Q&A sheet:** `docs/Planning/qa-sheet.md`.
- **Known bugs, ranked:** `docs/known-bugs.md`. No severity 1. One severity 2: the SBI-after-RBI double count in the news search engine.
- **Documentation final:**
  - The README's status and links.
  - The architecture's stale screens row.
  - The Expo notes.
  - The skill test report, regenerated.
  - The tracker, the tasks list and the plan checklist.
  - D-064: the founder review, the backup video and the second laptop were taken off the to-do list.

## Why

The owner asked for the simple, non-testing tasks first: the slides, the one-pager, the demo script, the final docs with the known bugs, and the Q&A sheet.

## How to reproduce

Open the PPTX or the PDFs in `presentation/`. The figures quoted in them come from the tracker, the agents' reports and `demo-cases/`.

## Result

Slides checked page by page as rendered images. The one-pager fits one A4 page. No code changed.
