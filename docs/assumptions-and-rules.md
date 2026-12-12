# Formulas, assumptions and rules

Every number LoanPilot shows comes from the formulas below, run as tested code. The rules below were checked against official RBI sources before they were coded.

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
switching cost   = new processing fee + foreclosure charge on the old loan (only if the rules allow it) + GST on both + other costs (legal, valuation, stamp duty)
monthly saving   = old EMI − new EMI  (for the same remaining tenure)
break-even month = the first month in which the total saving reaches the switching cost
```

Switching is worth it only if the break-even month falls well before the end of the loan.

## Calculation conventions

- Money is calculated with decimal arithmetic, not floating point, and shown in rupees rounded to the paisa.
- GST at 18% is added to processing fees and to prepayment and foreclosure charges (R8). Other one-time charges (legal, valuation, stamp duty) are taken as given.
- Sanction and EMI dates fall on days 1 to 28 of a month (decision D-030).
- Re-planning uses only the charges and lock-in the rules allow, never the raw contract terms (decision D-029).
- Interest is calculated monthly on the reducing balance and rounded to the paisa, halves rounded up.
- The EMI is rounded up to the paisa, so the loan is always repaid within its tenure.
- The last EMI is adjusted so that the balance ends at exactly zero. A leftover balance below ₹1 is cleared with the payment that leaves it.
- When a floating rate changes, the EMI stays the same and the tenure changes. If the EMI is then too small to repay the loan within the maximum tenure for its type (home 360 months, car 84, education 180, personal 60, business 120), it is raised to the smallest EMI that does.
- Education loans: during the moratorium, simple interest builds up on the sanctioned amount and is added to the loan when the moratorium ends.
- Interest for the days between the sanction date and the first EMI period is not modelled.

## Indian rules to apply

Checked against official RBI sources on 12 December 2026 (decision D-027). Each rule is one tested function in `src/loanpilot/rules.py`.

| ID | Rule | Status | Source |
|---|---|---|---|
| R1 | Banks and NBFCs may not charge foreclosure or part-prepayment charges on floating-rate term loans to individuals for purposes other than business. | Verified | RBI circulars of 5 June 2012, 7 May 2014 and 2 August 2019 (banks, DBR.Dir.BC.No.08/13.03.00/2019-20); 14 July 2014 and 2 August 2019 (NBFCs) |
| R2 | For loans sanctioned or renewed on or after 1 January 2026: no pre-payment charges on floating-rate loans to individuals for non-business purposes, whatever the source of funds and without any minimum lock-in period. | Verified | RBI (Pre-payment Charges on Loans) Directions, 2025, RBI/2025-26/64, 2 July 2025, paras 3 and 5 |
| R3 | At a floating-rate reset on an EMI-based personal loan (home, car, education and personal loans to individuals), the lender must offer a higher EMI, a longer tenure or a mix, and the option to prepay. **Since 1 October 2025 a switch to a fixed rate is offered at the lender's option** (it was required before). A longer tenure must not cause negative amortisation. | Verified (corrected) | RBI/2023-24/55, 18 August 2023, updated 1 October 2025; Interest Rate on Advances (Amendment) Directions, 29 September 2025 |
| R4 | Fixed-rate loans (and other cases the 2025 Directions do not ban): charges follow the lender's policy, must be disclosed in the sanction letter, loan agreement and Key Facts Statement, and may not be charged if undisclosed. For term loans the charge is on the amount prepaid. | Verified | 2025 Directions, paras 6 and 9 |
| R5 | Floating-rate business loans to individuals and MSEs sanctioned on or after 1 January 2026: **no charges** for commercial banks (not small finance banks) and NBFC-UL; **no charges up to a sanctioned amount of ₹50 lakh** for small finance banks and NBFC-ML; otherwise the lender's disclosed policy. Where no charge is allowed, no lock-in either. | Verified (new detail) | 2025 Directions, para 5(ii) and (iii) |
| R6 | Banks must link new floating-rate retail and MSE loans from 1 October 2019 to an external benchmark, reset at least every 3 months; existing MCLR loans continue until repayment or renewal. | Verified | RBI/2019-20/53, 4 September 2019 |
| R7 | The external-benchmark rule covers banks only, so housing finance companies and NBFCs may price floating loans on their own reference rate. | Verified | RBI/2019-20/53 is addressed to banks only |
| R8 | GST at 18% on processing fees and on prepayment or foreclosure charges; none on the loan amount or interest. | Secondary sources only | Published by lenders and tax sites; to be checked against a CBIC notification (decision D-026) |

### What the rules need that the data does not hold

- **NBFC layer (R5).** The made-up NBFCs, housing finance companies and fintech lenders are given a layer in `LENDER_LAYERS` in `src/loanpilot/rules.py` (decision D-025, proposed values): Banyan Home Finance, Courtyard Housing Finance and Basalt Finance NBFC-ML; Saffron Credit NBFC-UL; Lantern Finance, Fernstack Loans and Larkline Credit NBFC-BL.
- **Contracts that break the rules.** Dataset v1 was generated before the rules were checked. 20 of the 24 floating business loans sanctioned in 2026 carry 2–4% charges and a 6-month lock-in that R5 does not allow (including demo case DC08). The engine flags them (skill 38) and never applies a charge the rules forbid.

### Repo rate history

The 2025–2026 decisions in `benchmark_rates.csv` match RBI's announcements: 5.25% from 5 December 2025, held through August 2026, 5.50% from 7 October 2026 and 6.00% from 4 December 2026. The earlier history (2015–2024) has not been checked yet.

## Assumptions

- All borrowers, loans, lenders, spreads, fees and offers are synthetic. Only the repo rate history is real; it comes from a secondary source and is to be verified against RBI (see the [data dictionary](data-dictionary.md), section 5.4).
- Market rates come from the synthetic rate table, not from a live source.
- Loans from before 1 April 2016 (the base-rate system) are not modelled.
- Tax benefits on loan interest (for example on home and education loans) are not included in the first version.
