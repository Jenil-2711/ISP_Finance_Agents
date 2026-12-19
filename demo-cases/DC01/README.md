# DC01: A refinance that clearly pays

**Borrower** B0001 · **Loan** LN00001 · **Event** `new_offer`

## The story

A large home loan with many years left and a high spread, and balance-transfer offers with a much lower spread.

## What it should conclude

Switching pays; the break-even month comes early.

## What you do on the screens

1. Pick borrower B0001 (DC01) on the top bar or the Portfolio cards.
2. Open Events, find 'Should I switch lenders?', choose LN00001 and press 'Check offers for this loan'.
3. Watch the live Trace, then open Refinance, Explanation and Approval.

## What the person gives

Nothing beyond choosing the loan: the engine checks every current offer itself.

## What the app showed (from `record.json`)

Mode: demo (the scripted stand-in, because no AI key is set). Every figure below is the engine's.

- Answer for LN00001: **Switch**. Best offer OF0211 at 8.35% a year (a teaser): switching costs ₹49,700.00, break-even in month 15 of 241, saving ₹7,91,344.70 by the end of the loan.
  - Break-even in month 15, 226 months before the loan ends.
  - Ask your current lender to match this offer before you switch.
  - OF0211 is a teaser offer: its discount rests on the teaser's terms.
  - OF0211 is a teaser offer at 8.35%: the cheapest on total cost over the whole loan (₹1,03,31,637.18 against ₹1,03,95,677.96 for OF0120), with a fee of ₹15,000 and other charges of ₹32,000. Its discount rests on the teaser's terms.
- Rules for LN00001: the rules allow a 0% part-prepayment charge, 0% foreclosure and no lock-in; the contract says 0.00%, 0.00% and 0 months; nothing breaks the rules.
- Recommended: **LN00001: Switch** (state: waiting_for_approval; options offered: LN00001: Switch; LN00001: Stay).

## Files

- `record.json`: the case as the app saved it (state, proposal, the scenarios, the Monitor's evidence, the Planner's reasons, the explanation with its marked figures, the rules panel, the live trace).
- `screens/`: screenshots of each screen for this case (made by `node scripts/check_demo_cases.js`).
