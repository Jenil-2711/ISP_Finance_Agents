# Problem statement

## The problem

Taking a loan is one of the biggest financial decisions most people make, but the tools they get are simple EMI calculators. They show one number for one moment and do not help when something changes.

Borrowers struggle with four questions:

1. **Choosing a loan.** Offers differ in interest rate, tenure, processing fee and other charges. The offer with the lowest EMI is often not the cheapest over the life of the loan.
2. **Choosing a tenure.** A longer tenure lowers the EMI but raises the total interest paid. Few borrowers see this trade-off clearly.
3. **Re-planning when life changes.** When the interest rate is reset, income changes or a bonus arrives, the borrower has to decide whether to change the EMI, change the tenure, prepay part of the loan, or invest the money instead.
4. **Switching lenders.** Another lender may offer a lower rate, but switching has costs (processing fee, foreclosure charges, legal and valuation fees). Borrowers rarely know whether, or when, switching actually saves money.

## Who it is for

Individual borrowers in India with a home, car, education or personal loan, or who are comparing offers for one.

## What LoanPilot does

- Compares loan options by their total cost over the whole loan.
- Shows how the EMI, total interest and tenure change against each other.
- Re-plans the loan when the interest rate changes, income changes or a bonus arrives, including the choice between prepaying and investing.
- Checks whether moving the loan to another lender saves money after all switching costs, and alerts the borrower once the break-even point is crossed.
- Explains every result in plain words and shows the numbers it is based on.

## What it does not do (out of scope)

- It does not apply for, approve or move any loan. The borrower makes and carries out every decision.
- It does not fetch live interest rates from banks. Rates come from a rate table that is updated by hand or provided by the professor.
- It does not give personalised financial, tax or legal advice.
- It does not store real customer data. All loan profiles are made up.
- Business loans are not covered.

## How we will know it works

- Every calculation matches a hand-worked or independently checked example in the automated tests.
- For each scenario in the demo (rate change, bonus, cheaper offer from another lender), LoanPilot gives a correct recommendation and a clear explanation, and waits for the person to approve it.
