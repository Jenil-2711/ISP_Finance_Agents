# DC08: A small-business borrower

**Borrower** B0008 · **Loan** LN00010 · **Event** `bonus`

## The story

A business term loan for a self-employed business owner, sanctioned after 1 January 2026 by an NBFC (middle layer) for 25,00,000.

## What it should conclude

Which prepayment rules apply to a business loan: the contract's 3.5% charges and 6-month lock-in break rule R5 and are flagged, and the plan uses the charge the rules allow (none).

## What you do on the screens

1. Pick borrower B0008 (DC08).
2. Open Events, 'A bonus: prepay or invest?', choose LN00010, give 2,00,000, an expected return of 7 and 'after tax', and press Start.
3. Open Explanation for the rule flags, then Rules for the panel showing what the contract says against what the rules allow.

## What the person gives

Only what the person can give, never assumed: amount inr = 200000, investment return pct = 7, return basis = after tax.

## What the app showed (from `record.json`)

Mode: demo (the scripted stand-in, because no AI key is set). Every figure below is the engine's.

- Option 'no prepayment' (LN00010): EMI ₹56,627.06, 50 months left, interest ₹6,26,019.32.
- Option 'prepay, keep the EMI, finish sooner' (LN00010): EMI ₹56,627.06, 44 months left, interest ₹4,99,183.03.
- Option 'prepay, keep the tenure, lower EMI' (LN00010): EMI ₹51,122.38, 50 months left, interest ₹5,73,471.30.
- Prepay or invest ₹2,00,000 on LN00010 at 7% a year after tax (the person's own figure): prepaying leaves ₹3,32,176.50 at the end of the loan (saves ₹1,26,836.29 interest, 6 months sooner, charge ₹0.00); investing leaves ₹2,67,504.57.
- Rule flag: LN00010: the contract term part_prepayment_charge_pct = 3.50% may not be allowed by rule R5 (NBFC-ML, sanctioned up to Rs 50 lakh: no charges). This is a flag for you, not a legal finding; the options above use the charge the rules allow.
- Rule flag: LN00010: the contract term foreclosure_charge_pct = 3.50% may not be allowed by rule R5 (NBFC-ML, sanctioned up to Rs 50 lakh: no charges). This is a flag for you, not a legal finding; the options above use the charge the rules allow.
- Rule flag: LN00010: the contract term lock_in_months = 6 may not be allowed by rule R5 (no lock-in may apply where pre-payment charges are not allowed). This is a flag for you, not a legal finding; the options above use the charge the rules allow.
- Rules for LN00010: the rules allow a 0% part-prepayment charge, 0% foreclosure and no lock-in; the contract says 3.50%, 3.50% and 6 months; 3 term(s) break the rules.
- Recommended: **prepay, keep the EMI, finish sooner** (state: waiting_for_approval; options offered: prepay, keep the EMI, finish sooner; prepay, keep the tenure, lower EMI; no prepayment).

## Files

- `record.json`: the case as the app saved it (state, proposal, the scenarios, the Monitor's evidence, the Planner's reasons, the explanation with its marked figures, the rules panel, the live trace).
- `screens/`: screenshots of each screen for this case (made by `node scripts/check_demo_cases.js`).
