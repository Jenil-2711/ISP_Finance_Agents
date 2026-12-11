# Demo cases

Random data does not reliably produce a clear demo, so the dataset includes 8 hand-built borrowers. Each has `is_demo_case = true` and a `demo_case_id` in `borrowers.csv`. They are built from fixed values in the generator, not drawn at random, and they follow the same rules as every other row.

The exact amounts, rates and dates are set when the dataset is generated, and are then recorded in this file.

| ID | Scenario | What it shows | What LoanPilot should conclude |
|---|---|---|---|
| DC01 | A refinance that clearly pays | A large home loan with many years left and a high spread, and a balance-transfer offer with a much lower spread and modest fees | Switching pays; the break-even month comes early |
| DC02 | A refinance that does not pay | A small spread gap, high switching fees and little tenure left | Stay with the current lender; the saving never covers the costs |
| DC03 | A fixed-rate loan where prepaying is expensive | A fixed-rate loan whose contract carries a prepayment charge that the rules allow | Prepaying costs more than it seems; the charge is shown |
| DC04 | A bonus: prepay or invest | A borrower who has just received a bonus | A side-by-side comparison of interest saved against investment growth, with the assumed return shown; the person decides |
| DC05 | The tenure stretches after a rate hike | A repo-linked floating loan where the EMI stayed the same after the hike, so the tenure grew | Shows how much longer the loan now runs and the options: raise the EMI, prepay, or accept the longer tenure |
| DC06 | A low headline rate that costs more in total | A teaser offer with the lowest rate but high fees, against a slightly higher rate with low fees | The teaser costs more over the loan |
| DC07 | Several loans where the order of repayment matters | One borrower with several loans at different rates and charges, and spare money each month | Which loan to pay down first, and why |
| DC08 | A small-business borrower | A business term loan for a self-employed business owner | Which prepayment rules apply to a business loan, and the plan that follows |
