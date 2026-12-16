# Data model

All data is synthetic except the RBI repo-rate history. The full column-by-column specification is the [data dictionary](../data-dictionary.md); this page shows the entities and how they connect. Dataset v1 is frozen; its `as_of` date is **11 December 2026**.

Conventions: CSV, UTF-8, one header row, LF line endings, rows sorted by primary key. Dates `YYYY-MM-DD`, months `YYYY-MM`. Money in rupees with 2 decimals (columns end `_inr`). Rates in percent a year with 2 decimals (columns end `_pct`). Yes/no as `true` or `false`; an empty field means not applicable. No names, phone numbers, emails or exact addresses: borrowers are IDs only.

## Entities and how they connect

```mermaid
erDiagram
  BORROWER ||--o{ LOAN : holds
  LENDER ||--o{ LOAN : issues
  LENDER ||--o{ OFFER : publishes
  LENDER ||--o{ RATE_TABLE : prices
  LENDER ||--o{ FEE_SCHEDULE : charges
  LENDER ||--o{ INTERNAL_RATE : "MCLR / reference rate"
  BORROWER ||--o{ LIFE_EVENT : has
  LOAN ||--o{ LIFE_EVENT : "part-prepayment"
  BENCHMARK_RATE ||--o{ LOAN : "repo-linked"
  LOAN |o--o| SANCTION_LETTER : "SL0001 to SL0060"
```

## The data files (dataset v1)

| File | Rows | Key | What it holds | Real or made up |
|---|---|---|---|---|
| `borrowers.csv` | 1,000 | `borrower_id` | Borrower profile | Made up |
| `lenders.csv` | 16 | `lender_id` | Lenders and type | Made up (fictional names) |
| `loans.csv` | 1,483 | `loan_id` | Each loan's contract and its simulated state on `as_of` | Made up |
| `benchmark_rates.csv` | 39 | `effective_date` | RBI repo-rate history, 15 Jan 2015 to 4 Dec 2026 | **Real**, public (from a secondary source, to verify against RBI) |
| `lender_internal_rates.csv` | 2,064 | lender, kind, date | Each lender's MCLR or reference rate | Made up, derived from the repo history |
| `rate_table.csv` | 15,738 | month, lender, loan type, rate type | Each lender's spread or fixed rate per month | Made up |
| `pricing_adjustments.csv` | 24 | lender type, score band | Extra rate by credit-score band | Made up |
| `fee_schedule.csv` | 122 | lender, loan type, rate type | Processing fees and contract prepayment terms | Made up (typical values to verify) |
| `loan_offers.csv` | 216 | `offer_id` | Offers open at or near `as_of` | Made up |
| `life_events.csv` | 2,176 | `event_id` | Income changes, bonuses, part-prepayments | Made up |
| `manifest.json`, `SHA256SUMS` | | | Version, `as_of`, seed, row counts; checksum of every file | Generated |

Dataset v1.1 (`data/v1.1/`) adds 60 sample sanction-letter PDFs, `SL0001` to `SL0060`, one for each loan that has a `sanction_letter_id` (the 10 demo loans and 50 others), with its own `SHA256SUMS`.

## Borrower (`borrowers.csv`)

| Field | Type | Range |
|---|---|---|
| `borrower_id` | text | `B0001` to `B1000` |
| `age` | integer | 23 to 62 |
| `city_tier` | text | `tier_1`, `tier_2`, `tier_3` |
| `employment_type` | text | `salaried`, `self_employed_professional`, `self_employed_business` |
| `monthly_net_income_inr` | money | 15,000 to 1,000,000 (after any income-change events) |
| `monthly_expenses_inr` | money | below income; excludes EMIs |
| `liquid_savings_inr` | money | 0 and up |
| `credit_score` | integer | 300 to 900 |
| `is_demo_case`, `demo_case_id` | yes/no, text | `DC01` to `DC08` or empty |

Calculated in code, not stored: the **credit score band** (`below_650`, `650_699`, `700_749`, `750_and_above`) and **total EMIs**. Derived for the screens: EMI share of income, spare money and an affordability status (ok; stretched above 50% of income; not affordable when spare money is below zero).

## Loan (`loans.csv`)

| Group | Fields |
|---|---|
| Identity | `loan_id` (`LN00001` and up), `borrower_id`, `lender_id`, `loan_type` (home, car, education, personal, business), `purpose` (personal or business) |
| Dates | `sanction_date` (2016-04-01 to `as_of`; decides which RBI rules apply), `first_emi_date` (the 5th of the month after sanction, after the moratorium for education loans) |
| Size | `sanctioned_amount_inr`, `original_tenure_months` (home 60 to 360, car 12 to 84, education 60 to 180, personal 12 to 60, business 12 to 120), `moratorium_months` (education only, 12 to 60) |
| Rate | `rate_type` (fixed or floating), `benchmark_type` (`repo`, `mclr`, `lender_reference_rate`; empty for fixed), `spread_pct` (floating), `fixed_rate_pct` (fixed), `reset_frequency_months` (repo 3, MCLR 6 or 12, reference rate 3), `credit_score_at_sanction` |
| Contract terms | `processing_fee_paid_inr`, `part_prepayment_charge_pct`, `foreclosure_charge_pct` (0 to 5), `lock_in_months` (0 to 24). Whether a charge may legally be applied is decided by a rule function, not by these columns |
| State on `as_of` | `emi_inr`, `outstanding_principal_inr`, `remaining_tenure_months`, calculated by the simulation and checked by tests |
| Letter | `sanction_letter_id` (`SL0001` to `SL0060`, or empty) |

All loans are active on `as_of`; closed loans are not included. A borrower may hold more than one loan of the same type. EMI burden is not capped: 9 borrowers pay more than 60% of income in EMIs (D-021). Generated mix: home 28.7%, car 20.0%, education 9.3%, personal 32.1%, business 9.9%.

## Lender and lender types (`lenders.csv`)

`lender_id` (`L01` to `L16`), `lender_name` (fictional), `lender_type`: public bank 3, private bank 4, housing finance company 2, NBFC 3, small finance bank 2, fintech 2.

For the RBI business-loan rule (R5), the made-up non-bank lenders are given an NBFC layer in code, not in the data (`LENDER_LAYERS` in `rules.py`, D-025): L08 Banyan, L09 Courtyard and L11 Basalt are NBFC-ML; L10 Saffron is NBFC-UL; L12 Lantern, L15 Fernstack and L16 Larkline are NBFC-BL.

## Lender offer (`loan_offers.csv`)

| Field | Meaning |
|---|---|
| `offer_id` | `OF0001` and up |
| `lender_id`, `loan_type`, `rate_type`, `benchmark_type` | What is offered |
| `spread_pct` / `fixed_rate_pct` | Floating spread or fixed rate, for the best credit band |
| `processing_fee_pct`, `processing_fee_min_inr`, `processing_fee_max_inr` | Fee as a percent, raised to the minimum or cut to the maximum |
| `other_charges_inr` | Legal, valuation and other one-time costs |
| `min_credit_score` | 700 for banks, 675 for housing finance companies, 650 for others, plus 25 for balance transfers |
| `max_tenure_months` | Eligibility |
| `is_balance_transfer` | The offer is for moving an existing loan |
| `is_teaser`, `teaser_discount_pct` | Low headline rate with high fees; the discount below the rate table |
| `valid_from`, `valid_to` | Some offers had already expired on `as_of` (10 offers expired on 30 Nov 2026) |

216 offers: 200 open on `as_of`, 10 expired, 6 teasers. A borrower's actual rate is the offer rate plus the premium for their credit band and lender type.

## Rate history

| Series | Source | Use |
|---|---|---|
| `benchmark_rates.csv` | RBI repo rate, 39 rows | Rate of every repo-linked loan: benchmark plus the loan's own spread |
| `lender_internal_rates.csv` | Made up: the repo rate in force 2 months earlier plus a fixed margin per lender (2.60 to 3.00 points for banks' MCLR, 3.00 to 3.30 for others' reference rate) | MCLR-linked and reference-rate loans |
| `rate_table.csv` | Made up: each lender's spread or fixed rate per loan type and month, `2016-04` to the `as_of` month | Pricing of new loans and offers |
| `pricing_adjustments.csv` | Made up: premium 0 for the best band, up to 0.60 (banks) or 0.65 (others) | Loan pricing by credit score |

A floating loan's rate is the benchmark in force on a reset date plus its own spread, and changes only on reset dates. Resets are **calculated** from the benchmark history and each loan's reset frequency; they are not stored as events.

## Life event (`life_events.csv`)

`event_id` (`EV00001` and up), `borrower_id`, `loan_id` (part-prepayments only), `event_date`, `event_type` (`income_change`, `bonus`, `part_prepayment`), `amount_inr`, `new_monthly_net_income_inr` (income change only), `prepayment_option` (`reduce_tenure` or `reduce_emi`).

## Loan details read from a letter (the Document Reader's record)

The 16 fields: `loan_type`, `purpose`, `lender`, `sanction_date`, `first_emi_date`, `amount`, `tenure`, `moratorium`, `rate_type`, `benchmark`, `rate` (spread or fixed rate), `reset`, `processing_fee`, `part_prepayment_charge`, `foreclosure_charge`, `lock_in`. Each reading holds: key, label, value (empty when missing), citation (the sentence from the letter), status (found, uncertain, missing) and a reason. The record is converted to the same field names as `loans.csv` so the engine's loan checks can run on it.

## Run-time records (code in `store.py`, `workflow/cases.py`)

| Record | Fields | Rules |
|---|---|---|
| **Event** | `event_type` (`rate_change`, `income_change`, `bonus`, `new_offer`, `letter_uploaded`, `borrower_question`), `borrower_id`, `loan_id`, `detail` | `detail` by type: rate_change (benchmark, old and new percent, effective date); income_change (new monthly income); bonus (amount, available savings); new_offer (offer ID); letter_uploaded (letter reference); borrower_question (masked text) |
| **Case** | case ID, event, borrower, loan, state, proposal, decision, checkpoint, history of transitions (from, to, by, note, time) | States `new`, `analysing`, `waiting_for_approval`, `approved`, `changed`, `rejected`, `handed_over`, `failed` |
| **Proposal** | options, recommended, explanation, `numbers_verified` | Recommended must be one of the options; "rejected" is reserved; verified comes from the number checker's own result |
| **Decision** | borrower, loan, event, options shown, recommended, chosen, reason, engine version, dataset version, numbers shown | A change or rejection needs a reason; records are never edited |
| **Baseline** | loan ID, decision ID, plan, the baseline it replaces | An approved plan replaces the previous baseline; old ones are kept |
| **Checkpoint** | run ID, state, time | Saved on every hand-over; numbered per run |
| **Trace event** | run ID, case ID, kind, tool, arguments, result, cost | Sent to the screen live |

Nothing with personal data is saved: every key and value (numbers too) is checked with the masker, using the borrower's known names and addresses, and a record that would be masked is refused.

## Where each entity is used

| Entity | Used by |
|---|---|
| Borrower, loan, life event | Borrower profile, loan status, re-planning, scenarios, affordability |
| Offer, rate table, fee schedule, pricing adjustments | Offer comparison, refinance scan |
| Repo history, internal rates | Rate lookups, next reset, benchmark-change detection |
| Sanction letter | Document Reader and its accuracy test |
