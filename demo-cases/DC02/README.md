# DC02: A refinance that does not pay

**Borrower** B0002 · **Loan** LN00002 · **Event** `new_offer`

## The story

A small spread gap, high switching fees and little tenure left.

## What it should conclude

Stay with the current lender; the saving never covers the costs.

## What you do on the screens

1. Pick borrower B0002 (DC02).
2. Open Events, 'Should I switch lenders?', choose LN00002 and press 'Check offers for this loan'.
3. Open Refinance, Explanation and Approval.

## What the person gives

Nothing beyond choosing the loan: the engine checks every current offer itself.

## What the app showed (from `record.json`)

Mode: demo (the scripted stand-in, because no AI key is set). Every figure below is the engine's.

- Answer for LN00002: **Stay**. No offer passes the break-even check.
  - Only 11 months left; refinancing rarely pays this late.
- Rules for LN00002: the rules allow a 0% part-prepayment charge, 0% foreclosure and no lock-in; the contract says 0.00%, 0.00% and 0 months; nothing breaks the rules.
- Recommended: **LN00002: Stay** (state: waiting_for_approval; options offered: LN00002: Stay).

## Files

- `record.json`: the case as the app saved it (state, proposal, the scenarios, the Monitor's evidence, the Planner's reasons, the explanation with its marked figures, the rules panel, the live trace).
- `screens/`: screenshots of each screen for this case (made by `node scripts/check_demo_cases.js`).
