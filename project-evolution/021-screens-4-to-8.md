# 021. Screens 4 to 8: trace, scenarios, refinance, explanation, approval

**Date and day:** 19 December 2026, Day 9
**Pull request:** none yet

## What changed

- **Five new pages of the website** (`cases.js`, `case-logic.js`, plus `charts.js`, `style.css`, `app.js`, `shell.js`): the live agent trace (4), scenario comparison (5), refinance view (6), explanation panel (7) and approval (8). They are separate pages (the owner's choice) that share one case header, a sub-menu and the top bar, which now has a **Trace** item; while a proposal waits, a compact approval bar sits at the bottom of every case page (D-052).
  - **Trace:** live over server-sent events with reconnection; the tool's name always, its engine result on request; the cost so far in rupees against the caps; on a hand-over, why it stopped, a form for the expected return or the lender's fee, and Resume.
  - **Scenarios and refinance:** tables and bars of the engine's own figures; the refinance page adds the verdict, cost lines, margin check and a break-even chart.
  - **Explanation:** the Explainer's sentences with each figure marked "✓ engine", assumptions, and how the number check went; only the engine's figures if the explanation could not be written.
  - **Approval:** Approve, Change (an option or one's own plan, with a reason), Reject (reason needed); refusals are shown and nothing is saved.
- **They show what the orchestrator now saves** ([020](020-orchestrator-saves-case-data.md)) and every amount is in rupees ([019](019-rupees-only.md)); this change adds no new backend behaviour except letting the backend serve the two new script files.
- **Tests:** 24 new, for the case logic (1,196 in all, with the earlier two changes); the "no arithmetic on money" test now covers the new files. Deliberate breakages (a wrong currency, an unbounded bar width) were each caught.
- **Real-browser checks** (`scripts/check_case_screens.js`, with `scripts/serve_fixtures.py` for borrowers rigged to fail): **1,269 checks pass** across eight sizes (320 to 1920 px wide, and a 200% zoom), every kind of case, hand-over and Resume, every way of deciding (including a stale page and the keyboard), a slow live trace with a dropped connection, malformed and duplicate events, a very large result, unknown cases and deep links. `scripts/check_screens.js` was updated for the new navigation (88 checks pass).
- **Found by looking at screenshots and fixed:** small tap targets on the result buttons, long figure chips overflowing narrow phones, a doubled number-check card, a gap under charts, a doubled "estimate" wording, and the break-even chart's labels colliding with its axis (they now sit in a key above the plot).

## Why

Plan item 6, screens 4 to 8: the trace, comparison, explanation and approval are where a person sees what the agents did and decides. They had to look like part of the existing system and not break the agents, the database or the stream.

## Honest limits

- Everything runs on the labelled demo model (no AI key yet); the live path has not been run against these pages.
- The AI-cost prices and caps are placeholders (in rupees); they understate a real AI's cost.
- The rupee-dollar rate checker is not built.
- The two browser checks are scripts run by hand, not part of `pytest`. Only Chromium was used.
- One earlier intermittent test failure (a concurrency test) is still unexplained; it did not recur.

## How to reproduce

```bash
python3 -m pytest -q
uvicorn loanpilot.backend.app:app --port 8781 &        # a throwaway LOANPILOT_DATA_DIR
python scripts/serve_fixtures.py --port 8790 --data /tmp/lp-a &
python scripts/serve_fixtures.py --port 8791 --data /tmp/lp-b --cap-per-run 0.00003 &
python scripts/serve_fixtures.py --port 8792 --data /tmp/lp-c --delay 0.7 &
node scripts/check_case_screens.js http://127.0.0.1:8781 http://127.0.0.1:8790 http://127.0.0.1:8791 http://127.0.0.1:8792 shots
```

## Result

All 1,196 tests pass; the case-screen browser check passes 1,269 of 1,269.
