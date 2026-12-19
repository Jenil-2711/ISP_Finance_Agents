# DC06: A teaser offer, and why total cost matters

**Borrower** B0006 · **Loan** LN00006 · **Event** `new_offer`

## The story

A teaser offer with the lowest headline rate but a high fee, against a slightly higher rate with a low fee (decision D-038).

## What it should conclude

LoanPilot flags the teaser, shows its fee, and says the discount rests on the teaser's terms. The person decides.

## What you do on the screens

1. Pick borrower B0006 (DC06).
2. Open Events, 'Should I switch lenders?', choose LN00006 and press 'Check offers for this loan'.
3. Open Refinance and Explanation.

## What the person gives

Nothing beyond choosing the loan: the engine checks every current offer itself.

## What the app showed (from `record.json`)

Mode: demo (the scripted stand-in, because no AI key is set). Every figure below is the engine's.

- Answer for LN00006: **Stay**. No offer passes the break-even check.
  - No lower-rate offer passes the break-even check.
  - OF0211 is a teaser offer at 8.45%: the cheapest on total cost over the whole loan (₹76,82,931.54 against ₹77,39,649.92 for OF0120), with a fee of ₹15,000 and other charges of ₹32,000. Its discount rests on the teaser's terms. Switching does not pass the checks today.
- Rules for LN00006: the rules allow a 0% part-prepayment charge, 0% foreclosure and no lock-in; the contract says 0.00%, 0.00% and 0 months; nothing breaks the rules.
- Recommended: **LN00006: Stay** (state: waiting_for_approval; options offered: LN00006: Stay).

## Files

- `record.json`: the case as the app saved it (state, proposal, the scenarios, the Monitor's evidence, the Planner's reasons, the explanation with its marked figures, the rules panel, the live trace).
- `screens/`: screenshots of each screen for this case (made by `node scripts/check_demo_cases.js`).
