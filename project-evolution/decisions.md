# Decisions log

Each big choice, the reason for it, and where it is recorded. Newest at the bottom.

| ID | Date | Decision | Why | Entry |
|---|---|---|---|---|
| D-001 | 11 Dec 2026 | Build **LoanPilot**: the Dynamic Loan Planner and the Refinancing and Balance-Transfer Agent combined. Chosen over the Personal Tax and Cash-Flow Agent and the Crypto Arbitrage Detector. | It fits the lending area of the course, its calculations are exact and testable, and it gives a clear live demo. | [001](001-final-idea-and-repo-setup.md) |
| D-002 | 11 Dec 2026 | Use **synthetic data** only. | Real loan data is confidential and cannot be obtained, and must not be used. | [002](002-synthetic-data-design.md) |
| D-003 | 11 Dec 2026 | Generate **one dataset once**, from a fixed seed, and freeze it as version 1 with checksums. | Every part of the project and every test then works on the same data, and results can always be reproduced. | [002](002-synthetic-data-design.md) |
| D-004 | 11 Dec 2026 | Use the **real RBI repo rate history** as the benchmark. Only lender spreads are made up. | It is public data and makes the rate story in the demo honest. | [002](002-synthetic-data-design.md) |
| D-005 | 11 Dec 2026 | Model a floating rate as **benchmark plus spread**. | A repo rate change moves every repo-linked loan equally, so real refinancing savings come from the spread gap. The Refinance Monitor only makes sense if the data works this way. | [002](002-synthetic-data-design.md) |
| D-006 | 11 Dec 2026 | **Calculate rate resets** from the benchmark and each loan's reset frequency; do not store them as events. Do not store values that can be calculated, such as total EMIs or the credit score band. | One source of truth: a stored copy could disagree with the calculation. | [002](002-synthetic-data-design.md) |
| D-007 | 11 Dec 2026 | Also model **older MCLR-linked loans**, from 1 April 2016. | More realistic: long home loans taken before October 2019 are still on MCLR. | [002](002-synthetic-data-design.md) |
| D-008 | 11 Dec 2026 | Keep **business loans** (small-enterprise term loans), about 10% of loans. | The project includes small-business owners, and the prepayment rules treat business loans differently. | [002](002-synthetic-data-design.md) |
| D-009 | 11 Dec 2026 | Add a **Scenario** agent. | The Planner needs "what if" cases worked out by the engine before it can choose between options. | [002](002-synthetic-data-design.md) |
| D-010 | 11 Dec 2026 | Add **8 hand-built demo cases**. | Random data does not reliably produce a clear demo. | [002](002-synthetic-data-design.md) |
| D-011 | 11 Dec 2026 | Keep **rules in tested code**, not in the data. The data holds only contract terms. | Whether a charge is allowed depends on the loan's type, purpose, rate type and sanction date; one tested function per rule avoids contradictions. | [002](002-synthetic-data-design.md) |
| D-012 | 11 Dec 2026 | Generate **sanction letters later**, as dataset v1.1, without changing any v1 file. | Their format depends on what the Document Reader extracts. Writing them now would mean rework. | [002](002-synthetic-data-design.md) |
| D-013 | 11 Dec 2026 | Build the generator with **Python's standard library only**, using only `random.random()` for randomness. | Python guarantees that `random.random()` gives the same sequence for the same seed in every version; other random functions can change between versions. No outside packages means no versions to drift. | [002](002-synthetic-data-design.md) |
| D-014 | 11 Dec 2026 | **No personal-looking data**: IDs only, no names, phone numbers or exact addresses; fictional lender names. | Privacy, and no confusion with real people or real lenders. | [002](002-synthetic-data-design.md) |
