# DC03: A fixed-rate loan where prepaying is expensive

**Borrower** B0003 · **Loan** LN00003 · **Event** `bonus`

## The story

A fixed-rate personal loan whose contract carries a prepayment charge that the rules allow.

## What it should conclude

Prepaying costs more than it seems; the charge is shown.

## What you do on the screens

1. Pick borrower B0003 (DC03).
2. Open Events, 'A bonus: prepay or invest?', choose LN00003, give 1,00,000, an expected return of 7 and 'after tax', and press Start.
3. Open Scenarios, Explanation and Rules to see the charge.

## What the person gives

Only what the person can give, never assumed: amount inr = 100000, investment return pct = 7, return basis = after tax.

## What the app showed (from `record.json`)

Mode: demo (the scripted stand-in, because no AI key is set). Every figure below is the engine's.

- Option 'no prepayment' (LN00003): EMI ₹23,001.34, 33 months left, interest ₹1,54,510.22.
- Option 'prepay, keep the EMI, finish sooner' (LN00003): EMI ₹23,001.34, 27 months left, interest ₹1,04,245.10, charges ₹3,966.19.
- Option 'prepay, keep the tenure, lower EMI' (LN00003): EMI ₹19,347.44, 33 months left, interest ₹1,29,965.35, charges ₹3,966.19.
- Prepay or invest ₹1,00,000 on LN00003 at 7% a year after tax (the person's own figure): prepaying leaves ₹1,48,621.71 at the end of the loan (saves ₹50,265.12 interest, 6 months sooner, charge ₹3,966.19); investing leaves ₹1,21,159.87.
- Rules for LN00003: the rules allow a 3.50% part-prepayment charge, 4.50% foreclosure and lock-in until 2026-09-12; the contract says 3.50%, 4.50% and 12 months; nothing breaks the rules.
- Recommended: **prepay, keep the EMI, finish sooner** (state: waiting_for_approval; options offered: prepay, keep the EMI, finish sooner; prepay, keep the tenure, lower EMI; no prepayment).

## Files

- `record.json`: the case as the app saved it (state, proposal, the scenarios, the Monitor's evidence, the Planner's reasons, the explanation with its marked figures, the rules panel, the live trace).
- `screens/`: screenshots of each screen for this case (made by `node scripts/check_demo_cases.js`).
