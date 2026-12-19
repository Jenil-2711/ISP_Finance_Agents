# DC04: A bonus: prepay or invest

**Borrower** B0004 · **Loan** LN00004 · **Event** `bonus`

## The story

A borrower who has just received a bonus of 3,00,000 (28 Nov 2026) and has savings of 4,50,000.

## What it should conclude

A side-by-side comparison of interest saved against investment growth, with the assumed return shown; the person decides.

## What you do on the screens

1. Pick borrower B0004 (DC04).
2. Open Events, 'A bonus: prepay or invest?', choose LN00004, give 3,00,000, an expected return of 7 and 'after tax', and press Start.
3. Open Scenarios for the side-by-side, then Explanation and Approval.

## What the person gives

Only what the person can give, never assumed: amount inr = 300000, investment return pct = 7, return basis = after tax.

## What the app showed (from `record.json`)

Mode: demo (the scripted stand-in, because no AI key is set). Every figure below is the engine's.

- Option 'no prepayment' (LN00004): EMI ₹35,989.04, 179 months left, interest ₹27,92,183.86.
- Option 'prepay, keep the EMI, finish sooner' (LN00004): EMI ₹35,989.04, 153 months left, interest ₹21,26,242.00.
- Option 'prepay, keep the tenure, lower EMI' (LN00004): EMI ₹33,023.30, 179 months left, interest ₹25,63,168.90.
- Prepay or invest ₹3,00,000 on LN00004 at 7% a year after tax (the person's own figure): prepaying leaves ₹10,43,086.32 at the end of the loan (saves ₹6,65,941.86 interest, 26 months sooner, charge ₹0.00); investing leaves ₹8,49,727.28.
- Rules for LN00004: the rules allow a 0% part-prepayment charge, 0% foreclosure and no lock-in; the contract says 0.00%, 0.00% and 0 months; nothing breaks the rules.
- Recommended: **prepay, keep the EMI, finish sooner** (state: waiting_for_approval; options offered: prepay, keep the EMI, finish sooner; prepay, keep the tenure, lower EMI; no prepayment).

## Files

- `record.json`: the case as the app saved it (state, proposal, the scenarios, the Monitor's evidence, the Planner's reasons, the explanation with its marked figures, the rules panel, the live trace).
- `screens/`: screenshots of each screen for this case (made by `node scripts/check_demo_cases.js`).
