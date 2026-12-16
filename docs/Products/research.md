# LoanPilot research notes (checked)

Session 2 routine: one sentence → research → check every fact → ask only checked sources → save.
Research run: Claude Research, 11 Dec 2026. Every fact below carries its source link and a traffic-light status:

- 🟢 **Keep**: source opened on 11 Dec 2026, and it says exactly this.
- 🟡 **To check / Fix**: comes from the AI research but not yet opened by us, or the sources disagree. Open it before quoting it.
- 🔴 **Crossed out**: could not be confirmed. Do not use.

Still to do by the team: (1) run the same prompt in **Gemini Deep Research** for a second opinion, (2) put the 🟢 links into a **Gemini Notebook** and ask "what does nobody offer yet?", (3) open every 🟡 link.

## Our idea in one sentence

We will help Indian home-loan borrowers decide what to do when their interest rate, income or a lender's offer changes, because today the default is that the bank quietly stretches their tenure, and the apps that advise them are paid by lenders and never say "stay put".

## 1. Is the pain real?

| Fact | Status | Source |
|---|---|---|
| India's retail loans outstanding: Rs 162 lakh crore, up 18.1% (Dec 2025 quarter). Home loans Rs 43 lakh crore, up 10.5%; number of active home loans up only 4.1%, so ticket sizes are rising. | 🟢 | [Outlook Business / PTI, citing CRIF High Mark](https://www.outlookbusiness.com/news/outstanding-retail-loans-up-18-to-162-lakh-cr-in-q3-home-loans-trail-at-105-report) |
| 690 million active retail loan accounts (Dec 2025). | 🟢 | [The Statesman, citing CRIF High Mark](https://www.thestatesman.com/business/indias-retail-credit-grows-18-yoy-to-rs-162-7-lakh-crore-in-q3-fy26-report-1503562047.html) |
| 2.29 crore active home loans; home-loan book Rs 42.1 lakh crore (Sept 2025). | 🟢 | [Angel One, citing CRIF High Mark](https://www.angelone.in/news/economy/psu-banks-now-control-half-of-india-s-home-loan-market) |
| About 82% of active home-loan accounts are "affordable housing" (H1 FY26), i.e. about 18% are larger loans. | 🟡 lender blog citing CRIF/CRISIL | [HomeFirst](https://homefirstindia.com/blog/article/india-affordable-housing-finance-market-2026/) |
| At Dec 2024, 61% of floating-rate loans were linked to an external benchmark and 36% still to MCLR. Only 44.6% of public-sector-bank floating loans were EBLR-linked, against 85.9% at private banks. | 🟢 | [Business Standard, citing RBI Annual Report](https://www.business-standard.com/amp/finance/news/sixty-one-per-cent-of-floating-rate-loans-linked-to-eblr-as-of-dec-2024-125053001013_1.html) |
| After 125 bps of repo cuts (Feb 2025–Feb 2026), PSBs' rate on *existing* loans fell only 77 bps. | 🟡 | [Angel One, citing RBI Bulletin](https://www.angelone.in/news/economy/rbi-flags-stronger-walr-transmission-by-private-banks-than-psbs) |
| 2022–23 rate hikes: one borrower's loan stretched from 230 to 345 months, running into his mid-70s. | 🟡 (the headline overstates its own article) | [Mint via Magzter](https://magzter.com/nb/stories/newspaper/Mint-Mumbai/HOME-LOAN-TENURES-JUMP-TO-OVER-50-YEARS-ON-RATE-HIKES) |
| US evidence of inertia: about 20% of households that should have refinanced did not (Dec 2010); median loss $160/month, about $11,500 in present value; $5.4 billion in total. Keys, Pope & Pope. India has no equivalent study. | 🟢 | [NBER Digest, Jan 2015](https://www.nber.org/digest/jan15/borrowers-forgo-billions-through-failure-refinance-mortgages) |
| Loans and advances were the largest RBI Ombudsman complaint category in FY25 (29.25% of 1.33 million). | 🟡 | [Business Standard](https://www.business-standard.com/amp/finance/news/rbi-ombudsman-complaints-fy25-rise-loans-credit-cards-125120101346_1.html) |

## 2. Who else solves it? (competitors)

| Company | What it does | What it misses | Customers / how it earns | Status | Source |
|---|---|---|---|---|---|
| GoCredit TARA | AI loan agent in Hindi or English. Scans "100+ RBI-registered lenders" and submits an application to the match you choose. Has 3 consent modes (Inform, Assist, Act) and a "tamper-evident, append-only" audit log. Re-checks eligibility after a salary change. | Built to arrange a *new* loan. No itemised switching cost, no "don't switch" verdict, no break-even alert. | Free for borrowers. "Earns a partnership fee from lenders only when a loan is successfully disbursed"; "may receive commissions from partner lenders". Claims 40 lakh+ users (unverified). | 🟢 | [gocredit.money/tara/loan-agent](https://gocredit.money/tara/loan-agent) |
| MinEMI (Easyway Fintech, 2024) | Reads your credit-bureau profile against 20+ banks' and NBFCs' policies to see if a balance transfer or consolidation can cut EMIs. | Focus on eligibility and lowering EMIs, not total cost over your holding period. No re-planning. | "Charges a transparent service fee" (amount not stated). Claims 1 lakh+ users. **The source is a sponsored press release**. | 🟢 (as a claim) | [Outlook Business, PR wire](https://www.outlookbusiness.com/spotlight/pr-wire/former-icici-bank-executive-kapil-makhija-builds-minemi-to-fix-what-most-indians-overpay-every-month-their-emis) |
| Ekatra (seller: Whixic Technologies) | iOS app. Links accounts through Account Aggregator, estimates home-loan overpayment, builds a refinance application, shortlists 3 banks; its team follows up with branches. | Only home-loan refinancing. No prepay-vs-invest, no re-planning on events. | Free; "No commissions from banks". Does not say how it will earn money. | 🟢 | [App Store](https://apps.apple.com/app/id6767125361) |
| FinPe | Home-loan savings estimate in under 2 minutes; suggests keep-EMI or keep-tenure. | Savings alerts and lender integrations are only **planned**. | Referral rewards; own revenue not stated. **Paid press release**, Nov 2025. | 🟢 (as a claim) | [Tribune / VMPL](https://www.tribuneindia.com/news/business/ex-shriram-finance-digital-growth-leader-launches-finpe-app-indias-first-data-driven-home-loan-savings-platform) |
| Paisabazaar | Loan and credit-card marketplace. | Lead-generation model: earns when you take a loan. | Core credit revenue Rs 125 crore in Q2 FY27, up 19%. 6.3 crore credit-score users, 82 lakh transacting. | 🟢 | [Indian Startup News](https://indianstartupnews.com/news/policybazaar-parents-revenue-hits-rs-2178-crore-in-q2-fy27-ceo-reacts-to-recent-irda-blow-12771819) |
| Refi Scout (US) | Checks mortgage rates daily (Federal Reserve data) and alerts you when refinancing makes sense; a 0–100 score that weighs rate drop, monthly saving and break-even. | US only. The page does not say whether closing costs are itemised. | **Borrower pays**: $6.99/month, $39.99/year or $99.99 once. | 🟢 | [Product Hunt](https://www.producthunt.com/products/refi-scout-mortgage-refinance-alerts) |
| Bank and website calculators (HDFC, Kotak, Moneyview, freefincal, arthgyaan, sum.money) | EMI, balance-transfer and prepay-vs-invest calculators. | Stateless: nothing saved, no alerts, rates held constant. Freefincal takes one lumped "fees" number. | Free; banks use them to attract transfers. | 🟡 (freefincal and arthgyaan not opened by us) | [freefincal](https://freefincal.com/home-loan-transfer-calculator/), [arthgyaan](https://arthgyaan.com/calculators/home-loan-prepayment-vs-investment-calculator.html) |
| Lakeview Rate Drop Alert (US) | Alerts when rates hit your target. | Run by a lender, as a retention tool; reportedly ignores closing costs. | Lender. | 🟡 | [Lakeview](https://lakeview.com/?p=3271) |
| Marketfeed | — | — | — | 🔴 Crossed out: no refinance product found; it appears to be a trading platform. | — |

## 3. Who would pay?

| Fact | Status | Source |
|---|---|---|
| A neutral refinance-alert tool can charge the borrower directly: Refi Scout charges $39.99/year (about Rs 3,400). | 🟢 | [Product Hunt](https://www.producthunt.com/products/refi-scout-mortgage-refinance-alerts) |
| Indian HR writing argues debt counselling is becoming an essential employee benefit ("an employee with 40% of pay committed to EMIs gains little from a mutual fund workshop"). | 🟢 (opinion piece) | [SHRM India](https://www.shrm.org/in/topics-tools/news/blogs/debt-counselling-is-the-new-essential-perk) |
| Employer-paid debt-counselling services cost about $3–12 per employee per month (US estimates). | 🟡 US estimate only | [TechnologyAdvice](https://technologyadvice.com/blog/human-resources/employee-financial-wellness/) |
| Lenders pay marketplaces when a loan is disbursed (GoCredit, Paisabazaar). We reject this to stay neutral: taking lead fees would also make us a Lending Service Provider under RBI's Digital Lending Directions 2025. | 🟢 for GoCredit / Paisabazaar; 🟡 for the LSP point (law-firm summary) | [GoCredit](https://gocredit.money/tara/loan-agent), [Legal500](https://www.legal500.com/developments/thought-leadership/the-rbis-digital-lending-directions-2025-a-unified-code-for-a-fragmented-sector/) |

## 4. Why now?

| Fact | Status | Source |
|---|---|---|
| RBI raised the repo rate by 50 bps to **6.00%** on **4 Dec 2026** (from 5.50%); SDF 5.75%, MSF 6.25%; stance "calibrated tightening". Every repo-linked borrower faces a reset now. | 🟢 | [RBI press release](https://www.rbi.org.in/scripts/FS_PressRelease.aspx?prid=64116) |
| No prepayment or foreclosure charge on floating-rate, non-business loans to individuals, for loans sanctioned or renewed from **1 Jan 2026**, whatever the source of funds, with no lock-in. Fixed-rate loans follow the lender's policy; undisclosed charges cannot be levied. So switching a floating home loan costs nothing at the old lender. | 🟢 | [RBI Directions, 2 Jul 2025](https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12878) |
| Every retail loan since 1 Oct 2024 must come with a Key Facts Statement showing an all-inclusive APR. | 🟡 | [RBI circular, 15 Apr 2024](https://rbi.org.in/scripts/NotificationUser.aspx?Id=12663) |
| At a rate reset, borrowers can choose a higher EMI or a longer tenure; tenure extension must not cause negative amortisation. | 🟡 | [RBI circular, 18 Aug 2023](https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=12529) |
| RBI's FREE-AI framework (Aug 2025) says final decisions should rest with humans. Matches "AI reasons, code enforces, humans decide". | 🟡 (via a secondary summary) | [RBI](https://rbi.org.in/scripts/FS_PressRelease.aspx?fn=2765&prid=61018), [Chambers](https://chambers.com/articles/a-framework-for-using-ai-in-the-indian-financial-sector) |
| RBI mis-selling directions from 1 Jan 2027 ban tying loans to insurance and hidden charges. | 🟡 | [Moneylife](https://www.moneylife.in/article/rbi-cracks-down-on-misselling-banks-barred-from-forced-bundling-dark-patterns-and-aggressive-sales-tactics/80785/129290.html) |

## Switching costs (for the engine)

| Fact | Status | Source |
|---|---|---|
| Typical total cost of a Rs 50 lakh balance transfer: Rs 25,000–75,000. Processing fee 0.5–1% + 18% GST; legal and valuation Rs 5,000–15,000; stamp duty by state; MOD Rs 500–3,000; franking Rs 100–500. | 🟢 | [sum.money](https://sum.money/in/discovery/loan-balance-transfer/) |
| **Gujarat**, from 10 Apr 2025: deposit of title deeds for loans up to Rs 1 crore is 0.25%, capped at **Rs 5,000**. | 🟢 (secondary summary; it advises checking the Act) | [TaxGuru](https://taxguru.in/corporate-law/stamp-duty-rates-gujarat2025-amendment-impact.html) |
| **Maharashtra** is 0.3%, but sources disagree on the cap (Rs 30,000 vs higher). | 🟡 Fix: sources conflict | [sum.money](https://sum.money/in/discovery/loan-balance-transfer/), [Khaitan & Co](https://www.khaitanco.com/sites/default/files/2022-02/Ergo_03022022.pdf) |

## AI risk (why code does the maths)

| Fact | Status | Source |
|---|---|---|
| GPT-4-Turbo with retrieval answered wrongly or refused on 81% of FinanceBench questions. | 🟡 | [arXiv 2311.11944](https://arxiv.org/abs/2311.11944v1) |
| Having the model write a program that code runs (Program of Thoughts) beat chain-of-thought by about 12% on average. | 🟡 | [arXiv 2211.12588](https://arxiv.org/abs/2211.12588) |

## Loan rules LoanPilot applies (from the repository)

The rules below are the ones coded in `src/loanpilot/rules.py` and checked against official RBI sources on 12 December 2026 (decision D-027). The full text and sources are in [assumptions-and-rules.md](../assumptions-and-rules.md). The research table above carries its own traffic-light status; this table carries the rule status used by the code.

| ID | Rule in one line | Status |
|---|---|---|
| R1 | No foreclosure or part-prepayment charge on floating-rate term loans to individuals for non-business purposes | Verified |
| R2 | Same ban for loans sanctioned or renewed on or after 1 Jan 2026, with no minimum lock-in | Verified |
| R3 | At a floating-rate reset the lender must offer a higher EMI, a longer tenure or a mix, and the option to prepay; a switch to fixed is at the lender's option since 1 Oct 2025 | Verified (corrected) |
| R4 | Fixed-rate loans: charges follow the lender's disclosed policy; undisclosed charges cannot be levied | Verified |
| R5 | Floating business loans sanctioned on or after 1 Jan 2026: no charges for commercial banks and NBFC-UL; none up to ₹50 lakh for small finance banks and NBFC-ML | Verified |
| R6 | Banks link new floating retail and small-business loans (from 1 Oct 2019) to an external benchmark | Verified |
| R7 | The benchmark rule covers banks only; HFCs and NBFCs may use their own reference rate | Verified |
| R8 | GST at 18% on processing fees and on prepayment or foreclosure charges | Secondary sources only |
