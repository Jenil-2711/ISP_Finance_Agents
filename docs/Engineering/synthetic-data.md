# Synthetic data

LoanPilot uses one synthetic dataset for the whole project. Real loan data is confidential and cannot be obtained, so every borrower, loan, lender, spread, fee and offer is made up. The only real data is the public RBI repo-rate history, used so the rate story in the demo is honest. The column-by-column specification is the [data dictionary](../data-dictionary.md); the decision is [002](../decisions/002-synthetic-data-only.md) and the freezing choice is [003](../decisions/003-one-fixed-dataset.md).

## Global settings

| Setting | Value |
|---|---|
| Dataset version | `1.0` (generator version `1.0.0`) |
| `as_of` date | 11 December 2026. Every date is on or before it. The generator never reads the computer's clock |
| Earliest sanction date | 1 April 2016 (loans from the older base-rate system are not modelled) |
| Random seed | `20261211`, also stored in `manifest.json` |
| Location | `data/v1/` (the letters are in `data/v1.1/`) |
| Size | 1,000 borrowers, 1,483 loans, 16 lenders, 216 offers |

All the fixed inputs are in `src/loanpilot/dataset/config.py`; changing anything there changes the dataset. The generator is `src/loanpilot/dataset/generate.py`.

## How it is generated

1. **Borrowers.** City tier (tier 1: 40%, tier 2: 35%, tier 3: 25%) and employment (salaried 65%, self-employed professional 15%, self-employed business 20%) are drawn; monthly income is a median per tier (₹85,000, ₹55,000, ₹38,000) times an employment factor (1.0, 1.3, 1.2) times a random log-normal spread, kept within ₹15,000 to ₹10,00,000 and rounded to ₹100. Expenses are 30% to 55% of income and liquid savings 0.5 to 10 times monthly income. The credit score rises with income, with random noise. Each borrower gets 1 loan (60%), 2 (30%) or 3 (10%).
2. **Lenders.** 16 fictional lenders: 3 public banks, 4 private banks, 2 housing finance companies, 3 NBFCs, 2 small finance banks, 2 fintechs. Names are invented and not checked against every registered lender.
3. **Benchmarks.** The real RBI repo history (39 decisions, 15 Jan 2015 to 4 Dec 2026). Lenders' internal MCLR (banks) and reference rates (others) are made up: the repo rate in force 2 months earlier plus a fixed margin per lender (2.60 to 3.00 points for MCLR, 3.00 to 3.30 for reference rates).
4. **Pricing.** Each lender's spread or fixed rate per loan type and month, for the best credit band, sits in a fixed part of each range by lender type (public banks cheapest, then private banks, housing finance companies, small finance banks, NBFCs, fintechs dearest). Each month there is a 10% chance a lender moves its price slightly. All values are multiples of 0.05. A credit-score premium is added by lender type and band.
5. **Loans.** Type, lender, amount, tenure, rate type and contract terms are drawn, then each loan is run through the month-by-month simulation to `as_of` to get its EMI, outstanding principal and remaining tenure. Part-prepayments from `life_events.csv` are applied.
6. **Offers.** Built from the rate table and fee schedule (see below), plus 10 expired offers and 6 teasers.
7. **Demo cases.** 8 hand-built borrowers are written from fixed values, not drawn at random, and follow the same rules as every other row.

## Ranges used

### Loans

| Loan type | Share (target) | Amount (₹) | Tenure choices (months) | Floating share | Typical effective rate bound |
|---|---|---|---|---|---|
| home | 30% | 5,00,000 to 2,00,00,000 | 60, 120, 180, 240, 300, 360 | 90% | 6.5% to 11% |
| car | 20% | 2,00,000 to 30,00,000 | 12, 24, 36, 48, 60, 72, 84 | 20% | 7.5% to 12.5% |
| education | 10% | 2,00,000 to 50,00,000 | 60, 84, 120, 144, 180 | 50% | 8% to 13% |
| personal | 30% | 50,000 to 25,00,000 | 12, 24, 36, 48, 60 | 5% | 10% to 24% |
| business | 10% | 2,00,000 to 1,00,00,000 | 12, 24, 36, 60, 84, 120 | 50% | 9% to 16% |

Generated mix: home 28.7%, car 20.0%, education 9.3%, personal 32.1%, business 9.9%. Education loans have a moratorium of 12 to 60 months (in steps of 6). Business loans go only to self-employed business owners. MCLR loans reset every 6 or 12 months (30% and 70%); repo and reference-rate loans every 3 months. Maximum tenures: home 360, car 84, education 180, personal 60, business 120.

### Floating spreads for the best credit band (percentage points)

| Benchmark | home | car | education | personal | business |
|---|---|---|---|---|---|
| repo | 2.50 to 3.50 | 3.60 to 5.20 | 4.10 to 5.50 | 6.10 to 12.00 | 5.10 to 7.50 |
| MCLR | 0.00 to 0.60 | 0.90 to 2.00 | 1.40 to 2.50 | 3.40 to 8.00 | 2.40 to 4.00 |
| Reference rate | 0.00 to 0.30 | 0.50 to 1.75 | 1.00 to 2.20 | 3.00 to 12.00 | 2.00 to 5.00 |

Fixed rates are the repo rate on the first of the month plus a margin: home 3.00 to 3.60, car 3.50 to 5.00, education 4.00 to 5.50, personal 6.00 to 15.00, business 5.00 to 8.00.

### Credit-score premium (percentage points, best band to lowest)

| Lender type | 750 and above | 700 to 749 | 650 to 699 | below 650 |
|---|---|---|---|---|
| Public and private banks | 0.00 | 0.10 | 0.30 | 0.60 |
| Small finance banks | 0.00 | 0.15 | 0.40 | 0.60 |
| Housing finance companies | 0.00 | 0.15 | 0.40 | 0.65 |
| NBFCs and fintechs | 0.00 | 0.25 | 0.45 | 0.65 |

### Fees and contract terms

| Loan type | Processing fee % | Minimum fee (₹) | Maximum fee (₹) |
|---|---|---|---|
| home | 0.25 to 0.75 | 2,000 | 15,000 (banks) |
| car | 0.25 to 1.00 | 1,500 | 10,000 (banks) |
| education | 0.00 to 1.00 | 0 | 10,000 |
| personal | 1.00 to 3.00 | 1,000 | none |
| business | 1.00 to 2.50 | 5,000 | none |

Contract terms written into loans: floating loans for personal purposes carry no prepayment or foreclosure charge and no lock-in; floating business loans carry charges of 2 to 4% and a 6-month lock-in; fixed loans carry charges and lock-in by type (for example personal: 2 to 4% part-prepayment, 3 to 5% foreclosure, 12-month lock-in). Whether a charge may legally apply is decided by a rule function, not by these columns. Typical charge values still need checking against published lender terms.

### Offers

- 216 offers: 200 open on `as_of` (valid 1 Dec 2026 to 28 Feb 2027): one new-loan offer per lender, loan type and rate type, plus balance-transfer offers for home, personal and business loans; 10 expired on 30 November 2026 to test validity checks; 6 teasers.
- Minimum credit score: 700 for banks, 675 for housing finance companies, 650 for others, plus 25 for balance transfers.
- Other charges (legal, valuation): home ₹10,000 to ₹25,000; business ₹5,000 to ₹15,000; car ₹0 to ₹2,000; education and personal ₹0.
- A teaser's headline rate is 0.10 points below the lowest other offer of the same kind; its processing fee is 1 to 2 points higher than the schedule (home 1.00, car 1.50, personal 2.00, business 1.50) and its other charges are ₹10,000 higher.

### Life events

`income_change`: 0 to 3 per borrower, mostly rises of 3 to 25%; 1 in 10 is a fall of 5 to 30%. `bonus`: about half of salaried borrowers, on 31 March of 2024, 2025 and 2026. `part_prepayment`: about 1 in 10 loans, after the lock-in, 5 to 20% of the balance. Rate resets are not stored; they are calculated.

## How a loan's state on `as_of` is simulated

Month by month from the first EMI: education moratorium interest is added when the moratorium ends; the EMI is calculated from the amount, the rate on the first day of the first EMI period and the original tenure; each month's interest uses the rate on the first day of that month's period; when the rate changes the EMI stays the same and the tenure changes, except that an EMI too small to repay within the maximum tenure is raised to the smallest that does (D-017); part-prepayments apply right after the last EMI due on or before their date. Tests run the same simulation and must get the same values.

## The 8 demo cases

| ID | Borrower and loan | Story |
|---|---|---|
| DC01 | B0001 / LN00001 | A refinance that clearly pays (home, floating, 9.40%; best offer OF0211) |
| DC02 | B0002 / LN00002 | A refinance that does not pay (11 months left) |
| DC03 | B0003 / LN00003 | A fixed-rate personal loan where prepaying is expensive (3.5% charge) |
| DC04 | B0004 / LN00004 | A ₹3,00,000 bonus: prepay or invest |
| DC05 | B0005 / LN00005 | The tenure stretches after a rate hike (171 months left, not 162) |
| DC06 | B0006 / LN00006 | A teaser offer is the cheapest on total cost (story changed, not the data, D-038) |
| DC07 | B0007 / LN00007 to LN00009 | Several loans: which to pay first |
| DC08 | B0008 / LN00010 | A small-business loan whose contract charges break rule R5 |

Full values: [demo-cases.md](../demo-cases.md); engine results: [demo-cases-results.md](../demo-cases-results.md).

## Sample sanction letters (dataset v1.1)

`src/loanpilot/dataset/letters.py` writes one text-based PDF per loan that has a `sanction_letter_id`: 60 letters, `SL0001` to `SL0060` (the 10 demo loans and 50 other loans, `RANDOM_SANCTION_LETTERS = 50`). Each letter states the 16 loan details in the sentences a lender would use, with lakh and crore grouping (₹55,00,000). Borrowers get a made-up name, PAN and account number marked SPECIMEN so the personal-data masking has something to hide. The letters are written from the loan's row in dataset v1 and nothing else, are byte-identical on every run, and have their own `SHA256SUMS`. No v1 file changes.

A set of difficult letters is built in code by `reader_eval.py` (307 in all): each charge or lock-in sentence removed in turn, the amount removed, a hidden instruction added, two loans in one file, a recipe, and a file that is not a PDF.

## How "version 1" is kept fixed

- One seeded random generator. Only Python's `random.random()` is used, because Python promises the same sequence for the same seed in every version; all other draws are built on top of it in our own tested code (`rng.py`).
- No packages outside Python's standard library, so there are no library versions to drift (the letters need `reportlab`, which is only used for v1.1).
- Sorted rows and fixed number formatting.
- `SHA256SUMS` holds a checksum of every v1 file; a test fails if any file changes.
- A test regenerates the whole dataset and checks every file byte for byte.
- `manifest.json` records the version, `as_of`, the seed and the row counts.
- `.claude/settings.json` denies the file tools from editing `data/v1/` and `data/v1.1/`.

## Privacy and honesty about the data

- No names, phone numbers, emails or exact addresses; borrowers are IDs only. A test checks that no column looks like a name, phone number or email.
- Lender names are fictional and must not match a real lender.
- The repo-rate history comes from a Shriram Finance article that compiles RBI's decisions (a secondary source). The 2025 to 2026 decisions match RBI's announcements; the earlier history (2015 to 2024) has not been checked yet.
- Fee values, NBFC layers and the made-up rates are realistic choices, not published terms.
- Dataset v1 was generated before the rules were checked, so 20 of the 24 floating business loans sanctioned in 2026 carry charges that R5 does not allow. The engine flags them and never applies a forbidden charge.
- There is no live feed of bank loan rates.
