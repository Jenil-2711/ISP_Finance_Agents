# Data dictionary: synthetic dataset v1

This is the specification of the synthetic dataset that LoanPilot uses for the whole project. The dataset was generated from it on 11 December 2026 and is frozen as **version 1** in [`data/v1/`](../data/v1/).

Items marked **To verify** still need checking against an official source. They do not change the structure of the data.

To rebuild the dataset: `python -m loanpilot.dataset.generate`. The generator is in [`src/loanpilot/dataset/`](../src/loanpilot/dataset/) and the validation tests are in [`tests/test_dataset.py`](../tests/test_dataset.py).

## 1. Why synthetic data

Real loan data is confidential and cannot be obtained. Every borrower, loan, lender, spread, fee and offer in this dataset is made up. The only real data is the public repo rate history in `benchmark_rates.csv`, which is used so that the rate story in the demo is honest.

## 2. Global settings

| Setting | Value |
|---|---|
| Dataset version | `1.0` |
| `as_of` date | `2026-12-11` (Day 1). Every date in the dataset is on or before `as_of`. The generator never reads the computer's clock. |
| Earliest sanction date | `2016-04-01`, when banks moved to MCLR. Loans from the older base-rate system are not modelled. |
| Random seed | `20261211`, also stored in `manifest.json` |
| Location | `data/v1/` |

## 3. Files

| File | Rows | Primary key | What it holds | Made up or real |
|---|---|---|---|---|
| `borrowers.csv` | 1,000 | `borrower_id` | Borrower profile | Made up |
| `lenders.csv` | 16 | `lender_id` | Lenders and their type | Made up (fictional names) |
| `loans.csv` | 1,483 | `loan_id` | Each loan's contract and its simulated state at `as_of` | Made up |
| `benchmark_rates.csv` | 39 | `effective_date` | RBI repo rate history | **Real**, public (see section 5.4) |
| `lender_internal_rates.csv` | 2,064 | `lender_id`, `rate_kind`, `effective_date` | Each lender's MCLR or reference rate over time | Made up, derived from the repo history |
| `rate_table.csv` | 15,738 | `month`, `lender_id`, `loan_type`, `rate_type` | Each lender's spread (floating) or fixed rate, per loan type and month | Made up |
| `pricing_adjustments.csv` | 24 | `lender_type`, `credit_score_band` | Extra rate charged by credit score band | Made up |
| `fee_schedule.csv` | 122 | `lender_id`, `loan_type`, `rate_type` | Processing fees and contractual prepayment terms | Made up (**To verify** typical values) |
| `loan_offers.csv` | 216 | `offer_id` | Offers open at or near `as_of`, derived from the rate table and fee schedule | Made up |
| `life_events.csv` | 2,176 | `event_id` | Income changes, bonuses and part-prepayments | Made up |
| `manifest.json` | 1 | none | Version, `as_of`, seed, generator version, row counts | Generated |
| `SHA256SUMS` | 11 | none | Checksum of every v1 file | Generated |

The demo scenarios are described in [`demo-cases.md`](demo-cases.md).

## 4. File format rules

- CSV, UTF-8, comma-separated, one header row, Unix line endings (LF).
- Rows sorted by the primary key, so the files are the same on every run.
- Dates: `YYYY-MM-DD`. Months: `YYYY-MM`.
- Money: Indian rupees, 2 decimal places, no thousands separators (for example `2500000.00`). Column names end in `_inr`.
- Rates: percent per year, 2 decimal places (for example `8.50` means 8.50% a year). Column names end in `_pct`.
- Yes/no values: `true` or `false`.
- An empty field means "not applicable" (null).
- No names, phone numbers, email addresses or exact addresses of any person. Borrowers are identified by ID only.

## 5. Columns

### 5.1 `borrowers.csv`

| Column | Type | Unit | Range or values | Notes |
|---|---|---|---|---|
| `borrower_id` | text | | `B0001`–`B1000` | |
| `age` | integer | years | 23–62 | Age on `as_of` |
| `city_tier` | text | | `tier_1`, `tier_2`, `tier_3` | No exact location |
| `employment_type` | text | | `salaried`, `self_employed_professional`, `self_employed_business` | |
| `monthly_net_income_inr` | money | INR per month | 15,000–1,000,000 | Income on `as_of`, after any income-change events |
| `monthly_expenses_inr` | money | INR per month | less than income | Living costs, not including EMIs |
| `liquid_savings_inr` | money | INR | 0 and up | Cash and liquid investments on `as_of` |
| `credit_score` | integer | | 300–900 | |
| `is_demo_case` | yes/no | | | `true` for the hand-built demo borrowers |
| `demo_case_id` | text | | `DC01`–`DC08`, or empty | See [`demo-cases.md`](demo-cases.md) |

Not stored, because they are calculated in tested code from other data:
- **Credit score band:** `below_650`, `650_699`, `700_749`, `750_and_above`.
- **Total EMIs:** the sum of the borrower's current EMIs in `loans.csv`.

### 5.2 `lenders.csv`

| Column | Type | Range or values | Notes |
|---|---|---|---|
| `lender_id` | text | `L01`–`L16` | |
| `lender_name` | text | Fictional, for example "Aravalli Bank" | Must not match a real lender |
| `lender_type` | text | `public_bank`, `private_bank`, `housing_finance_company`, `nbfc`, `small_finance_bank`, `fintech` | The type drives rates and fees |

Lenders by type: public bank 3, private bank 4, housing finance company 2, NBFC 3, small finance bank 2, fintech 2. The names are invented; they have not been checked against every registered lender.

Loan types by lender type. Every lender offers both fixed and floating rates for each loan type it offers.

| Lender type | home | car | education | personal | business |
|---|---|---|---|---|---|
| public_bank | yes | yes | yes | yes | yes |
| private_bank | yes | yes | yes | yes | yes |
| housing_finance_company | yes | | | | |
| nbfc | | yes | yes | yes | yes |
| small_finance_bank | yes | yes | | yes | yes |
| fintech | | | | yes | yes |

### 5.3 `loans.csv`

| Column | Type | Unit | Range or values | Notes |
|---|---|---|---|---|
| `loan_id` | text | | `LN00001` and up | |
| `borrower_id` | text | | must exist in `borrowers.csv` | |
| `lender_id` | text | | must exist in `lenders.csv` | Lender must offer this loan type |
| `loan_type` | text | | `home`, `car`, `education`, `personal`, `business` | |
| `purpose` | text | | `personal`, `business` | `business` for business loans, `personal` for the rest |
| `sanction_date` | date | | `2016-04-01` to `as_of` | Decides which RBI rules apply |
| `first_emi_date` | date | | after `sanction_date`, on or before `as_of` | Always the 5th of the month after the sanction month (after the moratorium for education loans). Every loan has paid at least one EMI by `as_of` |
| `sanctioned_amount_inr` | money | INR | by loan type | |
| `original_tenure_months` | integer | months | home 60–360, car 12–84, education 60–180, personal 12–60, business 12–120 | |
| `moratorium_months` | integer | months | education only, 12–60; empty for other types | Course period plus grace. Simple interest builds up during it and is added to the loan when it ends (section 7) |
| `rate_type` | text | | `fixed`, `floating` | |
| `benchmark_type` | text | | `repo`, `mclr`, `lender_reference_rate`; empty for fixed | See section 6 |
| `spread_pct` | rate | % a year | floating only; empty for fixed | Rate = benchmark + spread |
| `fixed_rate_pct` | rate | % a year | fixed only; empty for floating | |
| `reset_frequency_months` | integer | months | floating only: `repo` 3, `mclr` 6 or 12, `lender_reference_rate` 3; empty for fixed | Counted from the sanction date |
| `credit_score_at_sanction` | integer | | 300–900 | The borrower's score when the loan was priced. Decides the premium in `pricing_adjustments.csv` |
| `processing_fee_paid_inr` | money | INR | 0 and up | Paid at sanction |
| `part_prepayment_charge_pct` | rate | % of amount prepaid | 0–5 | Contract term. Whether it may legally be charged is decided by a rule function, not by this column |
| `foreclosure_charge_pct` | rate | % of outstanding principal | 0–5 | Contract term, same note |
| `lock_in_months` | integer | months | 0–24 | Months after sanction before prepayment is allowed by contract |
| `emi_inr` | money | INR | | Current EMI on `as_of`. Calculated by the simulation in section 7 and checked by tests |
| `outstanding_principal_inr` | money | INR | 0 and up | On `as_of`, calculated by simulation and checked by tests |
| `remaining_tenure_months` | integer | months | 1 and up | On `as_of`, calculated by simulation and checked by tests |
| `sanction_letter_id` | text | | `SL0001`–`SL0060`, or empty | Filled now for every demo loan and 50 other loans. The letters themselves are added in v1.1 (section 9) |

All loans in v1 are active on `as_of`. Closed loans are not included. A borrower may have more than one loan of the same type, including two home loans. EMI burden is not capped: 9 borrowers pay more than 60% of their income in EMIs.

Target mix of loans: home 30%, car 20%, education 10%, personal 30%, business 10%. Generated: home 28.7%, car 20.0%, education 9.3%, personal 32.1%, business 9.9%. Business loans go only to self-employed business owners.

Target share of floating-rate loans by type: home 90%, car 20%, education 50%, personal 5%, business 50%.

### 5.4 `benchmark_rates.csv` (real, public data)

| Column | Type | Unit | Notes |
|---|---|---|---|
| `effective_date` | date | | Date the repo rate change took effect |
| `repo_rate_pct` | rate | % a year | New repo rate from that date |
| `source_url` | text | | RBI page the value was taken from |

39 rows, exactly as provided by the group: every repo rate decision from 15 January 2015 to 4 December 2026, including meetings where the rate did not change. The rate in force on `2016-04-01` is 6.75% (from 29 September 2015). The source table also gave the change at each decision; it is not stored, because it can be calculated, and a test checks that it matches.

**Source:** the Shriram Finance article [Detailed historical repo rate trends in India](https://www.shriramfinance.in/fixed-deposit/articles/detailed-historical-repo-rate-trends-in-india), which compiles RBI's decisions. This is a secondary source, not RBI's own website. **To verify** against RBI's monetary policy statements.

### 5.5 `lender_internal_rates.csv`

| Column | Type | Unit | Values | Notes |
|---|---|---|---|---|
| `lender_id` | text | | | |
| `rate_kind` | text | | `mclr_1y` (banks), `reference_rate` (housing finance companies, NBFCs, fintechs) | |
| `effective_date` | date | | first day of each month | |
| `rate_pct` | rate | % a year | | |

Made up. For each month, a lender's rate is the repo rate in force 2 months earlier plus a fixed margin for that lender: 2.60–3.00 points for banks (MCLR), 3.00–3.30 points for other lenders (reference rate). So it moves in the right direction at roughly the right time. Because the lenders are fictional, their internal rates are fictional too.

### 5.6 `rate_table.csv`

| Column | Type | Unit | Notes |
|---|---|---|---|
| `month` | month | | `2016-04` to the `as_of` month |
| `lender_id` | text | | |
| `loan_type` | text | | |
| `rate_type` | text | | `fixed` or `floating` |
| `benchmark_type` | text | | For floating rows: the benchmark new loans use that month. Empty for fixed |
| `spread_pct` | rate | % a year | Floating rows only |
| `fixed_rate_pct` | rate | % a year | Fixed rows only |

This table holds each lender's pricing for its best credit score band. A loan's `spread_pct` or `fixed_rate_pct` is the value in this table for its sanction month, plus the premium in `pricing_adjustments.csv` for its lender type and the band of `credit_score_at_sanction`.

How the values are made:
- Each lender type sits in a fixed part of each price range: public banks at the cheapest end, then private banks, housing finance companies, small finance banks, NBFCs and fintechs at the dearest end.
- Floating spreads are a range per benchmark and loan type. Fixed rates are the repo rate on the first of the month plus a margin range per loan type.
- Each month there is a 10% chance that a lender moves its price slightly within its range.
- All values are multiples of 0.05.

### 5.7 `pricing_adjustments.csv`

| Column | Type | Unit | Notes |
|---|---|---|---|
| `lender_type` | text | | |
| `credit_score_band` | text | | The four bands in section 5.1 |
| `premium_pct` | rate | % a year | 0 for the best band, up to 0.60 (banks) or 0.65 (other lenders) for the lowest band |

### 5.8 `fee_schedule.csv`

| Column | Type | Unit | Notes |
|---|---|---|---|
| `lender_id` | text | | |
| `loan_type` | text | | |
| `rate_type` | text | | |
| `processing_fee_pct` | rate | % of loan amount | |
| `processing_fee_min_inr` | money | INR | |
| `processing_fee_max_inr` | money | INR | Empty if no cap |
| `part_prepayment_charge_pct` | rate | % of amount prepaid | Contract term written into new loans |
| `foreclosure_charge_pct` | rate | % of outstanding principal | Contract term written into new loans |
| `lock_in_months` | integer | months | |

One schedule for the whole period: fees and contract terms do not change over time. Fees exclude GST; the engine adds 18% GST to fees and charges (rule R8 in [assumptions and rules](assumptions-and-rules.md)). Typical charge values must be checked against published lender terms (**to verify**).

Contract terms written into loans:
- Floating-rate loans for personal purposes: no prepayment or foreclosure charge and no lock-in.
- Floating-rate business loans: charges of 2–4% and a 6-month lock-in.
- Fixed-rate loans: charges and lock-in by loan type (for example personal loans 2–4% part-prepayment, 3–5% foreclosure, 12-month lock-in).

Whether a charge may legally be applied is decided by a rule function, not by these columns.

### 5.9 `loan_offers.csv`

| Column | Type | Unit | Notes |
|---|---|---|---|
| `offer_id` | text | | `OF0001` and up |
| `lender_id` | text | | |
| `loan_type` | text | | |
| `rate_type` | text | | |
| `benchmark_type` | text | | Floating only |
| `spread_pct` | rate | % a year | Floating only |
| `fixed_rate_pct` | rate | % a year | Fixed only |
| `processing_fee_pct` | rate | % of loan amount | |
| `processing_fee_min_inr` | money | INR | |
| `processing_fee_max_inr` | money | INR | |
| `other_charges_inr` | money | INR | Legal, valuation and other one-time costs |
| `min_credit_score` | integer | | Eligibility |
| `max_tenure_months` | integer | months | |
| `is_balance_transfer` | yes/no | | `true` if the offer is for moving an existing loan |
| `is_teaser` | yes/no | | `true` for a low headline rate with high fees |
| `teaser_discount_pct` | rate | % a year | Teasers only; empty otherwise | How far the teaser's rate is below the rate table |
| `valid_from` | date | | |
| `valid_to` | date | | Some offers have already expired on `as_of`, to test validity checks |

There are 216 offers: 200 open on `as_of` (one new-loan offer per lender, loan type and rate type, plus balance-transfer offers for home, personal and business loans), 10 that expired on 30 November 2026, and 6 teasers.

- Every non-teaser offer's rate equals the rate table for that lender, loan type and rate type, in the month of `valid_from`. Its processing fee equals the fee schedule.
- A teaser's rate equals the rate table minus `teaser_discount_pct`. The discount is set so the teaser's headline rate is 0.10 points below the lowest other offer of the same kind. Its processing fee is 1–2 points higher than the fee schedule, and its other charges are ₹10,000 higher.
- Offer rates are for the best credit band. A borrower's actual rate adds the premium for their band.
- `min_credit_score`: 700 for banks, 675 for housing finance companies, 650 for others, plus 25 for balance transfers.

### 5.10 `life_events.csv`

| Column | Type | Unit | Notes |
|---|---|---|---|
| `event_id` | text | | `EV00001` and up |
| `borrower_id` | text | | |
| `loan_id` | text | | For `part_prepayment` only; empty otherwise |
| `event_date` | date | | On or before `as_of` |
| `event_type` | text | | `income_change`, `bonus`, `part_prepayment` |
| `amount_inr` | money | INR | Bonus amount or prepayment amount; empty for income change |
| `new_monthly_net_income_inr` | money | INR per month | `income_change` only |
| `prepayment_option` | text | | `reduce_tenure` or `reduce_emi`, for `part_prepayment` only |

Rate resets are **not** stored here. They are calculated from the benchmark history and each loan's reset frequency, so there is one source of truth.

- `income_change`: 0–3 per borrower. Mostly rises of 3–25%; 1 in 10 is a fall of 5–30%.
- `bonus`: about half of salaried borrowers, on 31 March of 2024, 2025 and 2026.
- `part_prepayment`: about 1 in 10 loans, after the lock-in, 5–20% of the balance.

## 6. How a loan's interest rate is worked out

- **Fixed loans:** the rate is `fixed_rate_pct` for the whole loan.
- **Floating loans:** the rate is the loan's benchmark plus its own `spread_pct`. The rate changes only on reset dates, every `reset_frequency_months` after the sanction date, using the benchmark in force on the reset date.
  - `repo`: bank loans sanctioned on or after 1 October 2019 use the RBI repo rate (**to verify** the rule and its date).
  - `mclr`: bank loans sanctioned before 1 October 2019 use the lender's 1-year MCLR.
  - `lender_reference_rate`: housing finance companies, NBFCs and fintechs use their own reference rate.
- A change in the repo rate moves every repo-linked loan by the same amount. So the real saving from refinancing comes from the gap between the old loan's spread and the new offer's spread, after switching costs.

## 7. How a loan's state on `as_of` is calculated

The simulation runs month by month from the first EMI to `as_of`:

1. **Education loans:** during the moratorium, simple interest on the sanctioned amount builds up each month at the loan's rate, and is added to the loan when the moratorium ends.
2. Calculate the EMI from the amount, the rate in force on the first day of the first EMI period, and the original tenure.
3. Each month's interest uses the rate in force on the first day of that month's period (one month before the EMI date).
4. When the rate changes, **the EMI stays the same and the tenure changes**, as in most Indian floating-rate loans. If the EMI is then too small to repay the loan within the maximum tenure for its type (home 360 months, car 84, education 180, personal 60, business 120), it is raised to the smallest EMI that does. This covers the case where the EMI no longer covers the monthly interest, and also stops the tenure going past the maximum.
5. Apply each part-prepayment in `life_events.csv` right after the last EMI due on or before its date, with its chosen option (reduce the tenure or reduce the EMI).
6. On `as_of`, record `emi_inr`, `outstanding_principal_inr` and `remaining_tenure_months` (months needed at the current EMI and the rate for the next period).

Conventions: interest is rounded to the paisa each month; the EMI is rounded up to the paisa; a leftover balance below ₹1 is cleared with the payment that leaves it; interest for the days between the sanction date and the first EMI period is not modelled.

Tests run the same simulation and must get the same values.

## 8. Test bounds

The generator does not draw rates from these ranges. They are limits that every effective rate in the data must stay within, at every date.

| Loan type | Effective rate | Tenure |
|---|---|---|
| home | 6.5%–11% | up to 30 years |
| car | 7.5%–12.5% | 1–7 years |
| education | 8%–13% | 5–15 years |
| personal | 10%–24% | 1–5 years |
| business (small-enterprise term loan) | 9%–16% | 1–10 years |

## 9. Versions

- **v1.0:** every file listed in section 3.
- **v1.1 (later):** sample loan sanction letters, generated in a fixed way from `loans.csv` once the Document Reader's needs are known. They go in `data/v1.1/`, one file per `sanction_letter_id` already in `loans.csv`, with their own checksum file. No v1.0 file changes.

## 10. How "version 1" is kept fixed

- One seeded random generator. Only Python's `random.random()` is used, because Python promises that it gives the same sequence for the same seed in every version. All other random draws (choices, normal distributions) are built on top of it in our own tested code.
- A test regenerates the whole dataset and checks that every file is identical, byte for byte.
- No packages outside Python's standard library, so there are no library versions to drift.
- Sorted rows and fixed number formatting.
- `SHA256SUMS` holds a checksum of every v1 file. A test fails if any file changes.
- `manifest.json` records the version, `as_of`, the seed and the row counts.

## 11. Validation tests

- Every loan points to an existing borrower and lender, and the lender offers that loan type.
- Floating loans have a benchmark, a spread and a reset frequency. Fixed loans have none of these.
- No date is after `as_of`. No sanction date is before `2016-04-01`.
- Every effective rate, at every date, is within the bounds in section 8.
- `emi_inr`, `outstanding_principal_inr` and `remaining_tenure_months` match a fresh run of the simulation.
- Non-teaser offers match the rate table. Teaser offers follow the teaser rule.
- Sensible patterns: on average, borrowers with higher credit scores pay lower spreads, and larger loans go to borrowers with higher incomes.
- No column contains anything that looks like a name, phone number or email address.
- The 8 demo borrowers exist and match [`demo-cases.md`](demo-cases.md).
- Checksums match `SHA256SUMS`.
