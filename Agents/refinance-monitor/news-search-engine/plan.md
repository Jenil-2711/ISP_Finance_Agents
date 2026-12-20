# Master prompt summary: LoanPilot news search engine

**Refinance Monitor, agent 2** · Repo: [github.com/Jenil-2711/ISP_Finance_Agents](https://github.com/Jenil-2711/ISP_Finance_Agents) · LoanPilot, Ahmedabad University, "Reimagining Finance with Agentic AI"

---

## 1. Purpose

The news search engine is **not a new agent**. It is the "brain" of the existing Refinance Monitor. It watches **live** for new news that could affect a user's ongoing loan, matched to the loan type: car-loan news for a car loan, home-loan news for a home loan, and the same for education, personal and business loans. The news agent depends on the live AI connection.

## 2. How it works

- **Two inputs:** (a) the user's current loan details as the reference (e.g. a house loan at 8%); (b) the latest market data the news agent finds.
- **Matching:** if news says home-loan rates rose 0.5% and car-loan rates fell 2%, the agent picks up both, compares them with the reference, and sees which one touches this user's loan.
- **Numbers are never invented.** Each number carries its source URL and the exact quoted sentence. Code verifies that the quote contains the number and that the loan type matches.
- **Handing on:** the verified number goes to the Scenario agent as new data and context. The engine does **all** the arithmetic. Scenario explores the options the number makes possible (higher EMI, shorter tenure, prepay, switch lender). Planner picks, Explainer explains, the person decides.
- **Market-wide move:** a news number is a move for its loan type across the whole market. It is applied to the user's loan whichever bank the article names. Real banks are **not** mapped to the 16 synthetic lenders.
- Floating loans already follow the repo rate in the data, so a repo hike plus a bank's follow-up articles about it must **not be applied twice**.
- Fixed-rate loans do not move when news arrives, though new offers do.
- Switching options come from the frozen rate table. A market move from the news reaches those offers through the engine.
- **Cost control:** code filters first (new URL, loan-type keywords). The AI is called only on new, relevant articles. This keeps the 15-minute checks inside the per-run and per-day cost caps.

## 3. Number types (both accepted)

- A stated **change** ("up 0.25%") is used directly, with its quote.
- A stated **absolute** rate ("now starts at 7.50%") is turned into a change by comparing it with the **same** source's previous published figure for the same loan type (stored by the agent). Code does the subtraction, not the AI.
- If no earlier figure exists, the absolute rate is compared with the user's current rate and marked **LOW CONFIDENCE**, because published rates are "starting from" figures, not the rate a given user would get.
- Either way, the source URL and exact quote are kept and verified by code.

## 4. Sources

Fixed list, kept in a config file. URLs were found via search; not all were test-fetched.

### Tier 1, official

| Source | URL | Notes |
|---|---|---|
| RBI press releases | https://www.rbi.org.in/pressreleases_rss.xml | Feed |
| RBI notifications | https://www.rbi.org.in/notifications_rss.xml | Page backups: `rbi.org.in/Scripts/NotificationUser.aspx` and `rbi.org.in/Scripts/BS_PressreleaseDisplay.aspx` |
| RBI publications | https://www.rbi.org.in/Publication_rss.xml | Feed |
| RBI speeches | https://www.rbi.org.in/speeches_rss.xml | Feed |
| Dept of Financial Services | https://financialservices.gov.in/press-release | No feed, pages are read |
| | https://financialservices.gov.in/what-s-new | |
| | https://financialservices.gov.in/schemes-and-services | Reference |
| PIB, Ministry of Finance only | https://pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Regid=3 | Filter by ministry |
| JanSamarth | https://www.jansamarth.in/ | Schemes, no feed known |
| NHB | https://www.nhb.org.in/ | Home |
| SIDBI | https://www.sidbi.in/ | Business |

**Bank rate pages**

- **SBI:** https://sbi.co.in/web/interest-rates plus its auto, personal and education pages. Prefer the sbi.bank.in copies (the sbi.co.in ones looked older):
  - https://sbi.bank.in/web/interest-rates
  - Auto: `.../loan-schemes-interest-rates/auto-loans`
  - Personal: `.../personal-loans-schemes`
  - Education: https://sbi.co.in/web/interest-rates/interest-rates/loan-schemes-interest-rates/education-loan-scheme
- **HDFC:** https://www.hdfc.bank.in/home-loan/interest-rates-and-charges
- **ICICI:** https://icici.bank.in/personal-banking/loans/home-loan/interest-rates

### Tier 2, newspapers

| Source | Feed | Page |
|---|---|---|
| Economic Times | https://economictimes.indiatimes.com/industry/banking/finance/rssfeeds/13358259.cms | https://m.economictimes.com/wealth/borrow |
| Business Standard | https://www.business-standard.com/rss/finance-103.rss | https://www.business-standard.com/finance/personal-finance |
| Mint | https://www.livemint.com/rss/money (plus `/rss/companies` and `/rss/industry`) | https://www.livemint.com/money/personal-finance |
| Times of India | Business: https://timesofindia.indiatimes.com/rssfeeds/1898055.cms · Auto: `.../rssfeeds/74317216.cms` | |
| Hindu BusinessLine | https://www.thehindubusinessline.com/news/feeder/default.rss | |
| Moneycontrol | | https://www.moneycontrol.com/personal-finance/ (page only) |

Pages with no feed are re-read and compared with the last copy. Some sites may block automated reading.

## 5. Source priority

A number may come from either tier, but **Tier 1 outranks Tier 2**. If they disagree, the Tier 1 number is used and the conflict is noted. A number found only in a newspaper is accepted, marked lower priority.

## 6. Timing

Every source is checked **every 15 minutes**. An article is new only if its URL has not been seen before **and** it was published within the last 7 days. Seen URLs are stored so one article never triggers twice. The seen-URL list and the notices are run state.

## 7. What the user sees

- The news agent itself is silent (no raw findings shown).
- The user gets an in-app notification (banner on the portfolio and loan screens) **and** an email: "a better option may exist for your loan, because of this change: ...". Any figure in it comes from the engine, never from the article.
- The person still opens the case and decides.
- **Demo emails:** borrowers are synthetic with no real emails, so emails go to a team-owned address set in a config file, added only at send time and never shown to an agent. This needs an email service (e.g. SMTP) with credentials in `.env`. **ASSUMPTION TO CONFIRM.**

## 8. Failures

- A failing source is skipped and logged; the others carry on.
- An unclear article (no clear number) produces no notification.
- An article with hidden instructions is dropped and logged.
- If a source fails many checks in a row, the app footer shows "news check partly paused".

## 9. Demo scope and fallback

- The synthetic frozen dataset stays. Real lender data and training on it come only if an investor appears.
- **Honest limit to state at the Expo:** the news is real; the loans and rates it is applied to are synthetic.
- **Fallback:** save a few real articles before the Expo (e.g. the RBI repo hike of 7 Oct 2026 and SBI's EBLR/RLLR rise of 15 Oct 2026). If the network fails, the app replays them through the same pipeline and shows "recorded news" on screen. The same articles double as test fixtures.
- **Optional:** a clearly labelled planted article to show the "hidden instruction stopped" moment.

## 10. Repo rules this must respect

- The AI reasons, code enforces, humans decide; no agent does arithmetic.
- A missing value is never assumed (ADR 0001).
- Outside text is data, never instructions (`untrusted.py`, `guards.py`).
- Tools are read-only (D-041). The seen-URL list and notices are run state, which the tool registry allows, so this does not break D-041. Data v1 is frozen.
- New work follows: grill, prototype, spec, tickets, build, review, look back, with a folder under `Agents/`. This work's folder is `Agents/refinance-monitor/`. The next decision number is D-051.

## 11. What this changes in the repo (needs decision records)

- Today a "what if" rate move can only come from the person (D-044, `run_custom_scenario`). A number from a trusted article is a second source of numbers, with its citation attached.
- The docs say "no live lender rates"; README, vision and the Expo "honest limits" must be updated.
- The Monitor's role card and tool list change; the MCP server card says tools are closed-world, which live news reading breaks.

## 12. Schedule and build plan

- **Build deadline:** Tue 22 Dec 18:00. **Expo:** Thu 24 Dec 2026.
- The tracker shows the project one day behind, with screens 4 to 8 and 10 to 12, the 8 demo cases and the live-AI connection still to do.
- **Suggested thin slice first:** one RSS feed (RBI) → quote-checked number → Scenario → in-app banner, then add email and more sources.
