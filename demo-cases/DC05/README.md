# DC05: The tenure stretches after a rate hike

**Borrower** B0005 · **Loan** LN00005 · **Event** `rate_change`

## The story

A repo-linked floating loan where the EMI stayed the same after the hike, so the tenure grew.

## What it should conclude

Shows how much longer the loan now runs (171 months, not 162) and the options: raise the EMI, prepay, or accept the longer tenure.

## What you do on the screens

1. Pick borrower B0005 (DC05).
2. Open Events, 'A rate change the engine found', and press 'Analyse this change' on the 4 Dec 2026 row.
3. Open Scenarios, Explanation and Approval.

## What the person gives

Nothing beyond choosing the loan: the engine checks every current offer itself.

## What the app showed (from `record.json`)

Mode: demo (the scripted stand-in, because no AI key is set). Every figure below is the engine's.

- Option 'keep the EMI, change the tenure' (LN00005): EMI ₹31,361.24, 171 months left, interest ₹23,20,968.92.
- Option 'keep the end date, raise the EMI' (LN00005): EMI ₹38,367.77, 119 months left, interest ₹15,42,494.89.
- Option 'a mix: EMI halfway' (LN00005): EMI ₹34,864.51, 140 months left, interest ₹18,48,587.43.
- Option 'base case' (LN00005): EMI ₹31,361.24, 171 months left, interest ₹23,20,968.92.
- Option 'EMI +10%' (LN00005): EMI ₹34,497.37, 143 months left, interest ₹18,88,321.52.
- Option 'benchmark +0.50 points' (LN00005): EMI ₹31,361.24, 181 months left, interest ₹26,37,691.86.
- Option 'benchmark -0.50 points' (LN00005): EMI ₹31,361.24, 162 months left, interest ₹20,52,897.86.
- Option 'benchmark +0.25 points' (LN00005): EMI ₹31,361.24, 176 months left, interest ₹24,72,294.50.
- Option 'benchmark -0.25 points' (LN00005): EMI ₹31,361.24, 166 months left, interest ₹21,81,682.37.
- Option 'income -20%' (LN00005): EMI ₹31,361.24, 171 months left, interest ₹23,20,968.92.
- Rules for LN00005: the rules allow a 0% part-prepayment charge, 0% foreclosure and no lock-in; the contract says 0.00%, 0.00% and 0 months; nothing breaks the rules.
- Recommended: **keep the end date, raise the EMI** (state: waiting_for_approval; options offered: keep the end date, raise the EMI; a mix: EMI halfway; keep the EMI, change the tenure).

## Files

- `record.json`: the case as the app saved it (state, proposal, the scenarios, the Monitor's evidence, the Planner's reasons, the explanation with its marked figures, the rules panel, the live trace).
- `screens/`: screenshots of each screen for this case (made by `node scripts/check_demo_cases.js`).
