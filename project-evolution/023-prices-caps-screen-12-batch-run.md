# 023. Real prices and caps, screen 12, the estimate label and the batch run

**Date and day:** 20 December 2026, Day 10
**Pull request:** see the branch `claude/vibrant-sagan-nl2by1`

## What changed

- **Real AI prices and cost caps** (D-055). `llm.DEFAULT_PRICING` is Claude Sonnet 5.5's list price ($2 and $10 per million input and output tokens) at a fixed 90 rupees per dollar: ₹180 and ₹900. The caps are ₹50 a case and ₹500 a day (`backend/app.py`, also the orchestrator's and the Document Reader's defaults). The environment still overrides both, and an empty setting (as copied from `.env.example`) counts as not set. `/api/health` names the prices; in demo mode the cost box says the amount is not real spending. The eight demo records changed by one line each: the demo cost.
- **Screen 12, the disclaimer and privacy page** (D-056), at `#/about`, linked from every footer. Screen 11 stays on the trace page.
- **The switch answer as an estimate**: "An estimate: confirm with your bank before you act." now sits right under the verdict on the Refinance view.
- **Plan item 7.9, the batch run** (D-057): `python -m loanpilot.agents.refinance_monitor.batch_run` sends every open loan of every borrower through the whole app on the demo model and writes [batch-run.md](../Agents/refinance-monitor/reports/batch-run.md): 1,483 loans, 1,000 borrowers, 94 s; 1,354 waiting for approval (Stay 1,054, Switch 22, Wait 278), 129 handed over asking for the lender's fee; 0 crashes, 0 unexplained alerts.
- **The intermittent concurrency failure** was re-tried: 210 runs of the three concurrency tests (150 six at a time) and four full runs under load all passed. Not reproduced; no change.
- **The Roast Room conditions** were removed from the plan (D-058).
- **Tests:** 8 new (1,247 in all). Browser checks: `check_screens.js` 100/100, `check_case_screens.js` 1,582/1,582, `check_demo_cases.js` 535/535 (the demo screenshots were refreshed).

## Why

The owner asked for the remaining build items to be finished and tested: the prices (rate chosen by the owner) and caps (set by measurement, at the owner's request), page 12 only, the batch on the demo model.

## Honest limits

- The caps rest on an estimate from the demo cases' input size; measure the first live cases and change them if needed.
- The batch run uses the demo model, which records the independent check's verdict: it proves the app's path on every loan, not the AI's judgement.
- "No unexplained alert" is defined by us (D-057); the plan does not define it.
- The concurrency failure's cause is still unknown.

## How to reproduce

```bash
python3 -m pytest -q
python -m loanpilot.agents.refinance_monitor.batch_run
python3 scripts/build_demo_cases.py
```
