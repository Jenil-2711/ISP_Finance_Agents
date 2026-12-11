# Formulas, assumptions and rules

Every number LoanPilot shows comes from the formulas below, run as tested code. Rules marked **To verify** must be checked against the official source before they are coded.

## Formulas

Notation: `P` = loan amount (principal), `R` = annual interest rate, `r = R / 12` = monthly rate, `n` = tenure in months.

### EMI

```
EMI = P × r × (1 + r)^n / ((1 + r)^n − 1)
```

If `r = 0`, then `EMI = P / n`.

### Floating rate

```
rate on a reset date = benchmark in force on that date + the loan's spread
```

The benchmark is the RBI repo rate, the lender's MCLR or the lender's reference rate (see the [data dictionary](data-dictionary.md), section 6). The rate changes only on reset dates. When it changes, the EMI stays the same and the tenure changes, as in most Indian floating-rate loans.

### Amortisation, month by month

```
interest_m  = balance_(m−1) × r
principal_m = EMI − interest_m
balance_m   = balance_(m−1) − principal_m
```

### Total cost of a loan

```
total cost = sum of all EMIs + processing fee + other charges
total interest = sum of all EMIs − P
```

### Tenure for a given EMI

```
n = −log(1 − P × r / EMI) / log(1 + r)      (only if EMI > P × r)
```

### Part-prepayment

After a prepayment, the outstanding balance falls by the prepaid amount. Then either:

- **keep the EMI** and recalculate the tenure (usually saves more interest), or
- **keep the tenure** and recalculate the EMI.

### Prepay vs invest

- **Prepay:** total interest saved over the rest of the loan, minus any prepayment charge.
- **Invest:** the same amount grown at an assumed annual return for the same period.

The assumed return, and whether it is before or after tax, must always be shown to the person. The result is a comparison under stated assumptions, not a certainty.

### Refinancing break-even

```
switching cost   = new processing fee + foreclosure charge on the old loan + other costs (legal, valuation, stamp duty)
monthly saving   = old EMI − new EMI  (for the same remaining tenure)
break-even month = the first month in which the total saving reaches the switching cost
```

Switching is worth it only if the break-even month falls well before the end of the loan.

## Calculation conventions

- Money is calculated with decimal arithmetic, not floating point, and shown in rupees rounded to the paisa.
- Interest is calculated monthly on the reducing balance and rounded to the paisa, halves rounded up.
- The EMI is rounded up to the paisa, so the loan is always repaid within its tenure.
- The last EMI is adjusted so that the balance ends at exactly zero. A leftover balance below ₹1 is cleared with the payment that leaves it.
- When a floating rate changes, the EMI stays the same and the tenure changes. If the EMI is then too small to repay the loan within the maximum tenure for its type (home 360 months, car 84, education 180, personal 60, business 120), it is raised to the smallest EMI that does.
- Education loans: during the moratorium, simple interest builds up on the sanctioned amount and is added to the loan when the moratorium ends.
- Interest for the days between the sanction date and the first EMI period is not modelled.

## Indian rules to apply

| Rule | Status |
|---|---|
| Lenders may not charge foreclosure or part-prepayment charges on floating-rate term loans taken by individuals for purposes other than business (RBI). | To verify |
| RBI (Pre-payment Charges on Loans) Directions, 2025: no prepayment charges on floating-rate loans to individuals for non-business purposes, for loans sanctioned or renewed on or after 1 January 2026. | To verify |
| On a floating-rate loan reset, lenders must tell the borrower and offer choices such as increasing the EMI, lengthening the tenure or a mix of both, and the option to switch to a fixed rate (RBI, 2023). | To verify |
| Fixed-rate loans may carry prepayment or foreclosure charges as set out in the loan agreement. | To verify |
| The 2025 Directions also cover floating-rate business loans to individuals and micro and small enterprises, with conditions that depend on the type of lender. The exact conditions decide what applies to business loans. | To verify |
| From 1 October 2019, banks must link new floating-rate retail loans and loans to micro and small enterprises to an external benchmark, such as the RBI repo rate. Earlier loans stay on MCLR unless the borrower switches. | To verify |
| Housing finance companies and NBFCs may price floating-rate loans on their own reference rate. | To verify |
| GST is charged on processing fees and similar charges. | To verify |

## Assumptions

- All borrowers, loans, lenders, spreads, fees and offers are synthetic. Only the repo rate history is real; it comes from a secondary source and is to be verified against RBI (see the [data dictionary](data-dictionary.md), section 5.4).
- Market rates come from the synthetic rate table, not from a live source.
- Loans from before 1 April 2016 (the base-rate system) are not modelled.
- Tax benefits on loan interest (for example on home and education loans) are not included in the first version.
