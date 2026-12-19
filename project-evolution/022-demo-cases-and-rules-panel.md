# 022. The eight demo cases end to end, and the rules panel (screen 10)

**Date and day:** 19 December 2026, Day 9
**Pull request:** none yet

## What changed

- **`demo-cases/`: all eight demo cases, run end to end through the app and stored together** (D-053). `demo-cases/cases.json` says, for each case, the borrower and loan, the event the person starts and the only values the person gives (7% a year after tax, and the amounts: ₹1,00,000, ₹3,00,000, ₹1,00,000 and ₹2,00,000 for DC03, DC04, DC07 and DC08). `scripts/build_demo_cases.py` runs each case through the real backend (`src/loanpilot/demo_cases.py`) and writes, for every case, a `README.md` (the story, what to click, the engine's figures), a `record.json` (what the app saved: state, proposal, scenarios, Monitor evidence, Planner reasons, the explanation with its marked figures, the rules panel, the live trace) and, from the browser check, `screens/` (every page at a laptop and a phone size). An index lists all eight. Every case ends "waiting for approval": only a person decides.
- **Screen 10, the rules panel** (`#/rules/<loan>`): a Rules item in the top bar (it follows the loan), a "Rules for LN…" chip in every case header and a link from the loan page. It shows what the rules allow beside what the contract says, the rule that decided it with its verification status, the contract terms the rules do not allow, and all of R1 to R8 with how sure we are. `GET /api/rules/{loan}` now returns the contract's terms, the breaches and every rule too. DC08 shows three terms breaking R5.
- **Two gaps the cases showed, closed:** the Scenarios page now shows **prepay or invest side by side** (DC03, DC04, DC08), with the person's own return beside it; the Explanation page shows the engine's **ranking of the loans** (DC07), with the 0.10-point tie rule in words.
- **Bugs found by running the cases, fixed:** a which-loan-first question with no amount ended as "an unexpected problem" (the demo model could not read the tool's refusal); it now asks for the amount, and the orchestrator checks for it up front. Amounts in titles showed as "₹100000.0" (now "₹1,00,000"; a planner test that asserted the old text was updated). The demo's which-loan-first sentence read "Pay down put the money into…". The scenario charts were drawn at the wrong width, so on a phone the first chart's text was tiny (found by comparing each chart's width with its box; both browser checks now test it). The top bar wrapped one word per row between 770 and 1280 px wide with the new item; it now keeps its links on one row and moves the picker below.
- **Tests:** `tests/demo_cases` (35: each case against its stored record, each README against its record, what each case must show, nothing decided for the person, a missing return asks for it) and 4 new elsewhere (the rules panel, the saved comparison, the saved ranking, the missing amount); 1,235 tests in all.
- **Browser check** `scripts/check_demo_cases.js`: 535 checks across the eight cases at four sizes, plus the rules page; `check_case_screens.js` (1,581, now also checking every chart's width) and `check_screens.js` (88) re-run, all passing.

- **D-054, decided with the owner:** running DC03 showed two charges for the same ₹1,00,000 (₹4,130 in the options, ₹3,966.19 in the prepay-or-invest comparison) because `replan_part_prepayment` added the charge on top of the amount while the other two tools took it out of it. The amount now means "all the money spent, charge included" in every tool; DC03 shows ₹3,966.19 everywhere (₹96,033.80 reaches the loan), and a test checks the three tools agree. Loans with no charge (DC04, DC08) are unchanged.

## Why

Plan item 7 (L7): "all 8 demo cases work end to end in the app", and the owner asked for them to be made, tested on the screens and the architecture, and stored together. DC08 waited for the rules panel, by the owner's choice.

## Honest limits

- Everything runs on the demo model (no AI key yet). The live path has not been run.
- The plan's DC07 figure (15.65%) is for ₹3,00,000; the owner chose to keep the demo's ₹1,00,000 (16.86%).
- The browser checks are scripts run by hand; Chromium only. The screenshots are about 12 MB.
- Screens 11 and 12 are not pages of their own.

## How to reproduce

```bash
python3 scripts/build_demo_cases.py && python3 -m pytest -q tests/demo_cases
LOANPILOT_DATA_DIR=<empty folder> uvicorn loanpilot.backend.app:app --port 8801 &
node scripts/check_demo_cases.js http://127.0.0.1:8801
```
