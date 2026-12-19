# DC07: Several loans where the order of repayment matters

**Borrower** B0007 · all three loans · **Event** `borrower_question`

## The story

One borrower with a home loan, a car loan and a personal loan at different rates and charges, and spare money each month.

## What it should conclude

Which loan to pay down first, and why: the personal loan, where each rupee earns most after its charge.

## What you do on the screens

1. Pick borrower B0007 (DC07).
2. Open Events, 'Which loan should I pay down first?', give 1,00,000 and press Start.
3. Open Explanation for the engine's ranking, then Approval.

## What the person gives

Only what the person can give, never assumed: amount inr = 100000.

## What the app showed (from `record.json`)

Mode: demo (the scripted stand-in, because no AI key is set). Every figure below is the engine's.

- Rank 1: LN00009 returns 16.86% a year after a ₹3,966.19 charge and saves ₹25,132.09 interest on ₹96,033.80.
- Rank 2: LN00007 returns 8.64% a year after a ₹0.00 charge and saves ₹4,41,296.48 interest on ₹1,00,000.00.
- Rank 3: LN00008 returns 8.73% a year after a ₹3,966.19 charge and saves ₹27,587.82 interest on ₹96,033.80.
- Rules for LN00007: the rules allow a 0% part-prepayment charge, 0% foreclosure and no lock-in; the contract says 0.00%, 0.00% and 0 months; nothing breaks the rules.
- Rules for LN00008: the rules allow a 3.50% part-prepayment charge, 3.50% foreclosure and lock-in until 2025-02-10; the contract says 3.50%, 3.50% and 6 months; nothing breaks the rules.
- Rules for LN00009: the rules allow a 3.50% part-prepayment charge, 4.50% foreclosure and lock-in until 2026-04-15; the contract says 3.50%, 4.50% and 12 months; nothing breaks the rules.
- Recommended: **put the money into LN00009** (state: waiting_for_approval; options offered: put the money into LN00009; put the money into LN00007; put the money into LN00008).

## Files

- `record.json`: the case as the app saved it (state, proposal, the scenarios, the Monitor's evidence, the Planner's reasons, the explanation with its marked figures, the rules panel, the live trace).
- `screens/`: screenshots of each screen for this case (made by `node scripts/check_demo_cases.js`).
