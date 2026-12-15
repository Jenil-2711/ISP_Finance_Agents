# Brief: LoanPilot's first agent, built to sell

**Decision:** Should we build LoanPilot's first agent (the Document Reader) in a way that will sell, and which version?

**The business:** LoanPilot is a student project (Ahmedabad University, final demo at the Expo on 24 December 2026), not yet a company. It helps Indian home-loan borrowers decide what to do when their interest rate, income or a lender's offer changes. Today banks quietly stretch tenure after rate rises, and the apps that advise are paid by lenders and never say "stay put". The first agent, the Document Reader, reads a sanction letter (text PDF) and shows 16 loan details, each with proof from the paper, for the borrower to confirm. It never calculates; tested code does all the maths; the borrower decides. It is built and tested on made-up data (1,000 borrowers, 60 sample letters). No customers yet.

**Options:**
- **A. Big version:** all five agents (Document Reader, Refinance Monitor, Scenario, Planner, Explainer) for every loan type, sold to borrowers directly, with live lender rates.
- **B. Small version:** the Document Reader plus a refinance check for home loans only. It reads the sanction letter, shows the details with proof, and says switch or stay with the break-even month. Sold to employers as an HR benefit at Rs 999 per employee per year (guess).
- **C. No agent:** a free refinance checklist and spreadsheet for borrowers.

**Numbers:** 2.29 crore active home loans in India (CRIF High Mark, Sept 2025). A Rs 50 lakh balance transfer costs about Rs 25,000 to 75,000 (sum.money). A US refinance-alert tool charges $39.99 a year (Product Hunt). Guess: 1% of 2.29 crore borrowers at Rs 999 is about Rs 22.9 crore a year. A wrong number could cost a borrower lakhs, so every figure comes from tested code.

**Resources:** two students, 9 days to the Expo, no money, made-up data only, no real lender rates, no customers or interviews yet (assumed). Cost of the AI per run is small.

**Success:** by 24 December it reads 60 of 60 made-up letters correctly and gives the right switch-or-stay answer on 8 of 8 demo cases; in 10 employer or borrower interviews, at least 3 say they would pay (guess).

**Leaning:** Option B, because the paper-reading step is the part people feel and it is cheap to prove (the council tests this lean).

**Weights:** Hormozi 3 (pricing, offers, who pays is the question); Graham 2 (do people want it); Buffett 2 (a wrong number is the downside); Musk 2 (what to cut, speed, and the seat most likely to disagree).

**Assumptions:** (assumed) no paying customer has been talked to; (assumed) employers buy HR benefits on a per-employee price; (assumed) Rs 999 is a placeholder.
