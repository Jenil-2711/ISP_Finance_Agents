# Demo cases

Random data does not reliably produce a clear demo, so the dataset includes 8 hand-built borrowers. Each has `is_demo_case = true` and a `demo_case_id` in `borrowers.csv`. They are built from fixed values in the generator, not drawn at random, and they follow the same rules as every other row.

**The eight cases, run end to end through the app, are stored together in [`demo-cases/`](../demo-cases/README.md)**: one folder per case with its story, the steps to click, the engine's figures, a record of what the app saved and screenshots of every screen (decision D-053).

The values below are from dataset v1 on `as_of` (11 December 2026). "Rate now" is the rate in force on `as_of`, set at the latest reset on or before it. The months left are calculated at the rate for the current EMI period; a reset that falls inside that period applies from the next one. The conclusions in the table are what each case is built to show; LoanPilot's engine will calculate them on Days 4 to 7.

| ID | Scenario | What it shows | What LoanPilot should conclude |
|---|---|---|---|
| DC01 | A refinance that clearly pays | A large home loan with many years left and a high spread, and a balance-transfer offer with a much lower spread and modest fees | Switching pays; the break-even month comes early |
| DC02 | A refinance that does not pay | A small spread gap, high switching fees and little tenure left | Stay with the current lender; the saving never covers the costs |
| DC03 | A fixed-rate loan where prepaying is expensive | A fixed-rate loan whose contract carries a prepayment charge that the rules allow | Prepaying costs more than it seems; the charge is shown |
| DC04 | A bonus: prepay or invest | A borrower who has just received a bonus | A side-by-side comparison of interest saved against investment growth, with the assumed return shown; the person decides |
| DC05 | The tenure stretches after a rate hike | A repo-linked floating loan where the EMI stayed the same after the hike, so the tenure grew | Shows how much longer the loan now runs and the options: raise the EMI, prepay, or accept the longer tenure |
| DC06 | A teaser offer, and why total cost matters | A teaser offer with the lowest rate but a high fee, against a slightly higher rate with a low fee | The teaser comes out cheapest on total cost over the whole loan. LoanPilot says so, flags it as a teaser, shows its fee, and says the discount depends on the teaser's terms (decision D-038). The person decides |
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

## Findings from the engine (12 December 2026)

The calculation engine (built on Day 2) was run on every demo case. Most behave as designed. These need the group's attention before the Expo:

| Case | Finding |
|---|---|
| DC05 | The "162 months left" above is at the rate for the EMI period now running (8.45%). DC05 has not had its reset since the 4 December hike yet; from 18 February 2027 its rate is 8.95%, so it really needs **171** more months (232 in total, not 223). Say this when presenting. |
| DC06 | **Resolved (D-038): the story changed, the data did not.** It does not show what it was built to show. Over the whole loan the teaser OF0211 is the **cheapest** of the 23 eligible offers for B0006 (₹83,93,821.04 before GST, against ₹84,66,655.76 for OF0120), because its 1.40% fee is capped at ₹15,000 and its discount lasts the whole loan. Open: make teaser discounts temporary, raise teaser fees, or change the story. Under the proposed 36-month break-even limit, switching does not pass at all. |
| DC07 | Paying down the 20.45% personal loan first gives the best return (15.65% a year after its 3.5% charge and GST, when ₹3,00,000 goes into each loan), then the home loan, then the car loan. In the app the demo gives ₹1,00,000 (D-053): the personal loan is still first (16.86%), and the engine puts the free home loan (8.64%) before the car loan (8.73%) because loans within 0.10 points of each other are ordered with a no-charge loan first. |
| DC08 | With Basalt Finance as NBFC-ML (decision D-025) and ₹25 lakh sanctioned, RBI's 2025 Directions allow **no** prepayment charge and no lock-in, so the contract's 3.5% charges and 6-month lock-in are flagged as breaking rule R5. |
