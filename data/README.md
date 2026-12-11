# Data

LoanPilot uses one synthetic dataset for the whole project. Real loan data is confidential and cannot be obtained, so every borrower, loan, lender, spread, fee and offer is made up. The only real data is the public repo rate history.

- `v1/`: dataset version 1, generated on 11 December 2026 and frozen. Do not edit these files by hand: a test compares them with their checksums and with a fresh run of the generator.
- `v1.1/`: sample sanction letters, added later without changing any v1 file.

The full specification is in the [data dictionary](../docs/data-dictionary.md). To rebuild: `python -m loanpilot.dataset.generate`.

No real customer data is ever stored here.
