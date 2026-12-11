# Formulas, assumptions and rules

Every number LoanPilot shows comes from the formulas below, run as tested code. Rules marked **To verify** must be checked against the official source before they are coded.

## Formulas

Notation: `P` = loan amount (principal), `R` = annual interest rate, `r = R / 12` = monthly rate, `n` = tenure in months.

### EMI

```
EMI = P × r × (1 + r)^n / ((1 + r)^n − 1)
```

If `r = 0`, then `EMI = P / n`.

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
- Interest is calculated monthly on the reducing balance.
- The last EMI is adjusted so that the balance ends at exactly zero.

## Indian rules to apply

| Rule | Status |
|---|---|
| Lenders may not charge foreclosure or part-prepayment charges on floating-rate term loans taken by individuals for purposes other than business (RBI). | To verify |
| RBI (Pre-payment Charges on Loans) Directions, 2025: no prepayment charges on floating-rate loans to individuals for non-business purposes, for loans sanctioned or renewed on or after 1 January 2026. | To verify |
| On a floating-rate loan reset, lenders must tell the borrower and offer choices such as increasing the EMI, lengthening the tenure or a mix of both, and the option to switch to a fixed rate (RBI, 2023). | To verify |
| Fixed-rate loans may carry prepayment or foreclosure charges as set out in the loan agreement. | To verify |

## Assumptions

- All loan profiles are made up.
- Market rates come from the rate table, not from a live source.
- Tax benefits on loan interest (for example on home and education loans) are not included in the first version.
