# Calculations

Every number LoanPilot shows comes from the formulas below, run as tested code in `src/loanpilot/engine/` and `loan_math.py`. No agent does arithmetic. The rules were checked against official RBI sources before they were coded (D-027). The original statement is [assumptions-and-rules.md](../assumptions-and-rules.md).

Notation: `P` = principal, `R` = annual rate, `r = R / 12` = monthly rate (in code, percent / 1200), `n` = tenure in months.

## Conventions

- Money is `Decimal`, never floating point, in rupees to the paisa (`money.py`).
- Interest is calculated monthly on the reducing balance and rounded to the paisa, halves rounded up.
- The EMI is rounded **up** to the paisa, so a loan is always repaid within its tenure.
- The last EMI is adjusted so the balance ends at exactly zero; a leftover below ₹1 is cleared with the payment that leaves it.
- Sanction and EMI dates fall on days 1 to 28 (D-030); days 29 to 31 are refused with a clear message.
- Interest for the days between the sanction date and the first EMI period is not modelled.
- Rates and charges must be between 0% and 36% a year.
- Re-planning uses only the charges and lock-in the rules allow, never the raw contract terms (D-029).
- Explanations must use the engine's exact figures; a rounded figure is rejected.

## EMI

```
EMI = P × r × (1 + r)^n / ((1 + r)^n − 1)        (if r = 0, EMI = P / n)
```

Worked examples (from the tests and skills): ₹1,00,000 at 12% for 12 months = ₹8,884.88; ₹1,20,000 at 0% for 12 months = ₹10,000.00; ₹55,00,000 at 7.40% for 300 months = ₹40,287.44 (DC01 at sanction); ₹35,00,000 at 6.95% for 180 months = ₹31,361.24 (DC05).

## Amortisation, month by month

```
interest_m  = balance_(m−1) × r
principal_m = EMI − interest_m
balance_m   = balance_(m−1) − principal_m
```

Each month's interest uses the rate in force on the first day of that month's period. `engine/schedule.py` builds the full schedule; `simulation.py` runs a loan from its first EMI to a date.

## Floating rate and resets

```
rate on a reset date = benchmark in force on that date + the loan's spread
```

The benchmark is the RBI repo rate, the lender's MCLR or the lender's reference rate. The rate changes only on reset dates (every `reset_frequency_months` after sanction). When it changes, **the EMI stays the same and the tenure changes**, as in most Indian floating-rate loans. If the EMI is then too small to repay within the maximum tenure for the loan type (home 360 months, car 84, education 180, personal 60, business 120), it is raised to the smallest EMI that does (minimum EMI, skill 26). Forecasts hold benchmarks at their `as_of` value ("Floating rates stay at today's benchmark").

## Tenure for a given EMI

```
n = −log(1 − P × r / EMI) / log(1 + r)        (only if EMI > P × r)
```

The reverse: the largest whole-rupee loan whose EMI, rounded up to the paisa, is within a budget.

## Total cost

```
total interest = sum of all EMIs − P
total cost     = sum of all EMIs + processing fee + other charges (GST on the fee included)
```

Processing fee = amount × fee %, raised to the minimum or cut to the maximum (an empty maximum means no cap).

## Education loans

During the moratorium, simple interest builds up on the sanctioned amount and is added to the loan when the moratorium ends.

## Offers ranked by total cost

Offers are ranked by total cost over the whole loan, not by headline rate or EMI. The borrower's rate is the offer's rate plus the premium for their lender type and credit band. Offers are dropped when they are expired, when the tenure is too long, or when the borrower does not meet the eligibility filters; each drop carries a reason. A teaser offer is flagged. A floating offer's cost assumes the benchmark stays at today's level, and processing fees include 18% GST.

## Re-planning

| Event | What is calculated |
|---|---|
| Rate change | Up to four options: keep the EMI (tenure changes), keep the end date (EMI changes), a mix (EMI halfway between the two, rounded up to the paisa), switch to fixed. Each with EMI, months left, total interest, affordability |
| Part-prepayment | The balance falls by the amount prepaid (net of any allowed charge and GST). Either keep the EMI and shorten the loan, or keep the tenure and lower the EMI. Refused during a lock-in |
| Income drop | Affordability before and after, and what stretching each loan to its maximum tenure does |
| Income rise | What raising the EMI by each percentage (or a chosen amount) does to months left and interest |

## Prepay vs invest

- **Prepay:** interest saved over the rest of the loan, minus any prepayment charge.
- **Invest:** the same amount grown at the assumed annual return for the same period.
- They are compared by value at the end of the original loan term (a design choice confirmed on 12 Dec 2026, D-024). A buffer of savings is kept.
- The expected return and whether it is before or after tax come from the person; the tool refuses without them. The result is a comparison under stated assumptions, not a certainty.

## Which loan to pay first

Loans are ranked by the **yearly return** of putting the money into each one after charges (not by total interest saved, which wrongly favours loans with many years left, D-028). Within 0.10 points of each other, a loan with no charge goes first. Loans in a lock-in are left out with the reason.

## Charges and GST

```
charge = amount prepaid (or outstanding for foreclosure) × allowed % ;   GST = 18% of the charge
```

The amount of a prepayment is all the money the person spends, charge included (D-054): the charge and its GST are taken out of it and the rest reaches the loan. Example (DC03): prepaying ₹1,00,000 at a contract charge of 3.5% costs ₹3,966.19 (3.5% of ₹96,033.80 is ₹3,361.18, plus ₹605.01 GST) and ₹96,033.80 reaches the loan. (A charge of 3.5% on ₹1,00,000 would be ₹3,500.00 plus ₹630.00 GST = ₹4,130.00.) GST at 18% applies to processing fees and to prepayment or foreclosure charges; other one-time charges (legal, valuation, stamp duty) are taken as given. R8 is marked "secondary sources only" until a CBIC notification is checked (D-026).

## Refinancing

```
switching cost   = new processing fee + foreclosure charge on the old loan (only if the rules allow it)
                   + GST on the fees and charges + other charges
monthly saving   = old EMI − new EMI  (new loan for the same balance and the same months left)
break-even month = the first month in which the total saving reaches the switching cost
```

Example (DC01, offer OF0211): processing fee ₹15,000.00 + other charges ₹32,000.00 + GST ₹2,700.00 = ₹49,700.00; old EMI ₹47,245.46, new EMI ₹43,770.46, first-month saving ₹3,475.00; break-even in month 15 of 241.

- **Margin check** (proposed values, D-023): a switch passes only if the break-even month is in the first half of the months left **and** within 36 months.
- **Not scanned:** loans with fewer than 12 months left.
- **Alert repeat:** a declined alert is raised again only if the monthly saving has grown by more than 20%.
- **Same-lender repricing:** moving an MCLR loan to the same lender's repo-linked rate uses the conversion fee the person gives; without it the tool refuses (ADR 0001).

## Verdicts

Exactly one of **Switch**, **Stay**, **Negotiate** (ask the current lender to reprice) or **Wait** (a lock-in blocks a switch now, or the saving is not there yet). The verdict is advice; the borrower decides.

## Affordability

A borrower is **stretched** when EMIs are above 50% of income and **not affordable** when spare money is below zero (proposed levels, D-023). EMI share of income is rounded half up.

## Standard scenarios

Benchmark ±0.25 and ±0.50 points (floating loans only), income −20%, EMI +10%. The base case comes first; a scenario that fails is recorded as failed and the rest carry on.

## The rules (R1 to R8)

One tested function per rule, in `src/loanpilot/rules.py`; each result carries the rule's verification status.

| ID | Rule | Status |
|---|---|---|
| R1 | No foreclosure or part-prepayment charge on floating-rate term loans to individuals for non-business purposes | Verified |
| R2 | The same for loans sanctioned or renewed on or after 1 Jan 2026, with no minimum lock-in | Verified |
| R3 | Reset choices: higher EMI, longer tenure or a mix, plus the option to prepay; a switch to fixed is at the lender's option since 1 Oct 2025; no negative amortisation | Verified (corrected) |
| R4 | Fixed-rate loans: the disclosed contract charge applies; undisclosed charges may not be levied | Verified |
| R5 | Floating business loans from 1 Jan 2026: no charges for commercial banks and NBFC-UL; none up to ₹50 lakh for small finance banks and NBFC-ML; otherwise the lender's disclosed policy; no lock-in where no charge is allowed | Verified |
| R6 | Banks link new floating retail and small-business loans (from 1 Oct 2019) to an external benchmark | Verified |
| R7 | Housing finance companies and NBFCs may use their own reference rate | Verified |
| R8 | GST 18% on fees and charges | Secondary sources only |

Rule checks classify a loan by rate type, purpose, sanction date and lender type, then return the allowed charges and lock-in. A contract that breaks a rule is flagged (skill 38) and the engine never applies the forbidden charge. 20 of the 24 floating business loans sanctioned in 2026 carry charges and a lock-in that R5 does not allow, including demo case DC08.

## Assumptions

- All borrowers, loans, lenders, spreads, fees and offers are synthetic; only the repo history is real, from a secondary source still to verify against RBI.
- Market rates come from the synthetic rate table, not a live source.
- Loans from before 1 April 2016 are not modelled.
- Tax benefits on loan interest are not included.
