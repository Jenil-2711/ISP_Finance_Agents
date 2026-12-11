# Demo cases

Random data does not reliably produce a clear demo, so the dataset includes 8 hand-built borrowers. Each has `is_demo_case = true` and a `demo_case_id` in `borrowers.csv`. They are built from fixed values in the generator, not drawn at random, and they follow the same rules as every other row.

The values below are from dataset v1 on `as_of` (11 December 2026). "Rate now" is the rate in force on `as_of`, set at the latest reset on or before it. The months left are calculated at the rate for the current EMI period; a reset that falls inside that period applies from the next one. The conclusions in the table are what each case is built to show; LoanPilot's engine will calculate them on Days 4 to 7.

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

## The demo loans in dataset v1

| Case | Borrower | Loan | Lender (type) | Loan details | Values on `as_of` |
|---|---|---|---|---|---|
| DC01 | B0001 | LN00001 | Sparrow Small Finance Bank (small finance bank) | Home, floating, repo + 3.40 (including a 0.40 premium: score 655 at sanction, 792 now). Sanctioned 10 Mar 2021, ₹55,00,000, 300 months | Rate now 9.40% (reset on 10 Dec 2026, after the 4 Dec hike). EMI raised from ₹40,287.44 to ₹47,245.46 after the 2022–23 hikes, because otherwise the loan would have run past 360 months. Balance ₹51,07,583.98, 211 months left at the current period's 8.65%. Best regular balance-transfer offer: 8.45% |
| DC02 | B0002 | LN00002 | Tamarind Bank (private bank) | Home, floating, repo + 2.95. Sanctioned 20 Nov 2019, ₹12,00,000, 96 months | Rate now 8.45%. Balance ₹1,70,637.10, 11 months left. A home balance transfer costs at least ₹12,000 (₹10,000 other charges plus a minimum ₹2,000 fee) |
| DC03 | B0003 | LN00003 | Saffron Credit (NBFC) | Personal, fixed 16.80%. Sanctioned 12 Sep 2025, ₹8,00,000, 48 months. Part-prepayment charge 3.5%, foreclosure 4.5%, 12-month lock-in (ended 12 Sep 2026) | Balance ₹6,04,533.89, 33 months left |
| DC04 | B0004 | LN00004 | Aravalli Bank (public bank) | Home, floating, repo + 2.50. Sanctioned 3 Jul 2023, ₹40,00,000, 240 months. Bonus of ₹3,00,000 on 28 Nov 2026; savings ₹4,50,000 | Rate now 7.75%. Balance ₹36,45,647.55, 165 months left |
| DC05 | B0005 | LN00005 | Peacock Bank (private bank) | Home, floating, repo + 2.95. Sanctioned 18 Nov 2021 at 6.95% (repo 4.00%), ₹35,00,000, 180 months | Rate now 8.45%. EMI unchanged at ₹31,361.24; 61 EMIs paid and 162 left, so the loan now runs 223 months instead of 180 |
| DC06 | B0006 | LN00006 | Banyan Home Finance (housing finance company) | Home, floating, reference rate + 0.30. Sanctioned 20 May 2022, ₹45,00,000, 240 months | Rate now 8.75%. Balance ₹42,59,639.18. Lowest headline balance-transfer offer is a teaser (OF0211) at 8.35% with a 1.40% fee and ₹32,000 other charges; next best is 8.45% with a 0.35% fee |
| DC07 | B0007 | LN00007, LN00008, LN00009 | Sonmarg Bank, Kestrel Bank, Fernstack Loans | Home floating repo + 2.65 (no charges); car fixed 10.40% (3.5% charges); personal fixed 20.45% (3.5% part-prepayment, 4.5% foreclosure, lock-in ended). Income ₹2,60,000, expenses ₹90,000 | Balances ₹45,07,111.07, ₹5,37,337.65 and ₹3,11,890.24 |
| DC08 | B0008 | LN00010 | Basalt Finance (NBFC) | Business, floating, reference rate + 4.05. Sanctioned 16 Feb 2026 (after 1 January 2026), ₹25,00,000, 60 months. Contract charges 3.5% and 3.5%, 6-month lock-in | Rate now 12.55%. Balance ₹21,82,647.15, 50 months left |
