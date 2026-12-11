# 003. Synthetic dataset v1 generated

**Date and day:** 11 December 2026, Day 1
**Pull request:** [Jenil-2711/ISP_Finance_Agents#4](https://github.com/Jenil-2711/ISP_Finance_Agents/pull/4)

## What changed

- Added the repo rate history provided by the group (39 decisions, January 2015 to December 2026) and its source.
- Wrote the generator (`src/loanpilot/dataset/`) and the loan simulation it uses (`src/loanpilot/simulation.py`, `rates.py`, `loan_math.py`).
- Generated dataset v1 into `data/v1/`: 11 data files, a manifest and a checksum file.
- Added 36 automated tests: loan arithmetic, and every validation check in the data dictionary.
- Updated the data dictionary, demo cases, rules, README and plan to match the generated data. Every "to confirm" item is now settled.

## Why

The whole project needs one fixed, realistic dataset before the engine and the agents are built. The design was approved in entry [002](002-synthetic-data-design.md). The choices made while generating are in the [decisions log](decisions.md) (D-015 to D-020).

## How to reproduce

```bash
pip install -e ".[dev]"
python -m loanpilot.dataset.generate
pytest
```

The generator gives exactly the same files every time; a test checks this byte for byte.

## Result

| File | Rows |
|---|---|
| borrowers.csv | 1,000 |
| lenders.csv | 16 |
| loans.csv | 1,483 |
| benchmark_rates.csv | 39 |
| lender_internal_rates.csv | 2,064 |
| rate_table.csv | 15,738 |
| pricing_adjustments.csv | 24 |
| fee_schedule.csv | 122 |
| loan_offers.csv | 216 |
| life_events.csv | 2,176 |

- Loan mix: home 28.7%, car 20.0%, education 9.3%, personal 32.1%, business 9.9%.
- 129 older MCLR-linked loans; 143 loans with part-prepayments.
- `pytest`: 36 passed. The rate-bounds test checks 49,590 monthly rates; none is outside the bounds.
- The 8 demo cases behave as designed (see [demo cases](../docs/demo-cases.md)).
- Still to verify: the repo rate history against RBI, the RBI rules, and typical lender fees.
