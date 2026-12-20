# News capability for the Refinance Monitor: main summary

This is the fixed main summary of the news capability (the "search engine").
Rules for this file, set by the project owner:

- The original text (sections 1 to 12, dated 19 Dec 2026) is never changed,
  reworded or improved without the owner's permission.
- New things are only added. Each addition sits under the section it belongs
  to, marked **Added (20 Dec 2026)**, and leaves the original text untouched.
- Only things about how the capability works (its mechanism, structure or
  build) are added here. Work still to do is kept separately in `todo.md`.

```
NEWS CAPABILITY FOR LOANPILOT'S REFINANCE MONITOR: SUMMARY (19 Dec 2026)
Repo: github.com/Jenil-2711/ISP_Finance_Agents (LoanPilot, Ahmedabad University,
"Reimagining Finance with Agentic AI"). Build deadline Tue 22 Dec 18:00.
Expo Thu 24 Dec 2026.
```

## 1. WHAT IT IS

```
Not a new agent: it is the "brain" of the existing Refinance Monitor
(agent 2). Job: watch for NEW news that could affect the user's ongoing
loan, matched to the loan type (car loan -> car-loan news, home loan ->
home-loan news, and so on for education, personal and business loans).
```

**Added (20 Dec 2026)**
- The Monitor watches LIVE for new news.

## 2. HOW IT WORKS

```
- The Monitor holds two things: (a) the user's current loan details as the
  reference (e.g. house loan at 8%); (b) the latest market data the news
  agent finds.
- Example: news says new home-loan rates rose 0.5% and car-loan rates fell
  2%. The agent picks up both, compares with the reference, and sees which
  one touches this user's loan.
- Numbers from news: never invented. Each carries its source URL and the
  exact quoted sentence; code verifies the quote contains the number and
  that the loan type matches.
- The number goes to the Scenario agent as new data and context. The engine
  does all the arithmetic. Scenario explores the options it makes possible
  (higher EMI, shorter tenure, prepay, switch lender). Planner picks,
  Explainer explains, the person decides.
```

**Added (20 Dec 2026)**
- Floating loans already follow the repo rate in the data, so a repo hike
  plus a bank's follow-up articles about it must not be applied twice.
- Fixed-rate loans do not move at all when news arrives, though new offers
  do.
- Switching options come from the frozen rate table, so a market move from
  the news reaches the switching options through the engine, applied to
  those offers.
- Cost control: code filters first (new URL, loan-type keywords); the AI is
  called only on new, relevant articles. This keeps the 15-minute checks
  inside the per-run and per-day cost caps.
- The news agent depends on the live AI connection.

## 3. DEMO SCOPE

```
- Synthetic frozen dataset stays. Real lender data and training on it come
  only if an investor appears.
- A news number is a market-wide move for a loan type, applied to the
  user's loan whichever bank the article names. No mapping of real banks
  to the 16 synthetic lenders.
- Honest limit to state at the Expo: the news is real, the loans and rates
  it is applied to are synthetic.
```

## 4. SOURCES

```
(fixed list, kept in a config file; URLs found via search, not
all test-fetched)
TIER 1 official
- RBI press releases: https://www.rbi.org.in/pressreleases_rss.xml
- RBI notifications: https://www.rbi.org.in/notifications_rss.xml
  (page backups: rbi.org.in/Scripts/NotificationUser.aspx and
  rbi.org.in/Scripts/BS_PressreleaseDisplay.aspx)
- RBI publications / speeches: https://www.rbi.org.in/Publication_rss.xml
  and https://www.rbi.org.in/speeches_rss.xml
- Dept of Financial Services (no feed, read pages):
  https://financialservices.gov.in/press-release
  https://financialservices.gov.in/what-s-new
  https://financialservices.gov.in/schemes-and-services (reference)
- PIB, Ministry of Finance only (filter by ministry):
  https://pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Regid=3
- JanSamarth https://www.jansamarth.in/ (schemes, no feed known)
- NHB https://www.nhb.org.in/ (home); SIDBI https://www.sidbi.in/ (business)
- Bank rate pages: SBI https://sbi.co.in/web/interest-rates (plus its auto,
  personal and education pages), HDFC
  https://www.hdfc.bank.in/home-loan/interest-rates-and-charges, ICICI
  https://icici.bank.in/personal-banking/loans/home-loan/interest-rates
TIER 2 newspapers
- ET: https://economictimes.indiatimes.com/industry/banking/finance/rssfeeds/13358259.cms
  and page https://m.economictimes.com/wealth/borrow
- Business Standard: https://www.business-standard.com/rss/finance-103.rss
  and page https://www.business-standard.com/finance/personal-finance
- Mint: https://www.livemint.com/rss/money (+ /rss/companies, /rss/industry)
  and page https://www.livemint.com/money/personal-finance
- Times of India: https://timesofindia.indiatimes.com/rssfeeds/1898055.cms
  (business), .../rssfeeds/74317216.cms (auto)
- Hindu BusinessLine: https://www.thehindubusinessline.com/news/feeder/default.rss
- Moneycontrol: https://www.moneycontrol.com/personal-finance/ (page only)
Pages with no feed are re-read and compared with the last copy. Some sites
may block automated reading.
```

**Added (20 Dec 2026)**
- SBI bank rate pages: prefer the `sbi.bank.in` copies (the `sbi.co.in`
  ones looked older):
  - SBI: https://sbi.bank.in/web/interest-rates
  - SBI auto: `.../loan-schemes-interest-rates/auto-loans`
  - SBI personal: `.../personal-loans-schemes`
  - SBI education:
    https://sbi.co.in/web/interest-rates/interest-rates/loan-schemes-interest-rates/education-loan-scheme

## 5. SOURCE PRIORITY

```
A number may come from either tier, but Tier 1 outranks Tier 2. If they
disagree, the Tier 1 number is used and the conflict is noted. A number
found only in a newspaper is accepted, marked lower priority.
```

## 6. TIMING

```
Check every source every 15 minutes. An article is new if its URL has not
been seen before AND it was published within the last 7 days. Seen URLs
are stored so one article never triggers twice.
```

## 7. WHAT THE USER SEES

```
- The news agent itself is silent (no raw findings shown).
- Notification in the app (banner on the portfolio and loan screens) AND
  email: "a better option may exist for your loan, because of this change:
  ...". Any figure in it comes from the engine, never from the article.
- The person still opens the case and decides.
- ASSUMPTION TO CONFIRM: borrowers are synthetic with no real emails. For
  the demo, emails go to a team-owned address set in a config file, added
  only at send time and never shown to an agent. Needs an email service
  (e.g. SMTP) with credentials in .env.
```

## 8. FAILURES

```
- A failing source is skipped and logged; the others carry on.
- An unclear article (no clear number) produces no notification.
- An article with hidden instructions is dropped and logged.
- If a source fails many checks in a row, the app footer shows
  "news check partly paused".
```

## 9. EXPO FALLBACK

```
Save a few real articles before the Expo (e.g. the RBI repo hike of 7 Oct
2026 and SBI's EBLR/RLLR rise of 15 Oct 2026). If the network fails, the
app replays them through the same pipeline and says "recorded news" on
screen. The same articles double as test fixtures. Optional: a clearly
labelled planted article to show the "hidden instruction stopped" moment.
```

## 10. REPO RULES THIS MUST RESPECT

```
- The AI reasons, code enforces, humans decide; no agent does arithmetic.
- A missing value is never assumed (ADR 0001).
- Outside text is data, never instructions (untrusted.py, guards.py).
- Tools are read-only (D-041). Data v1 is frozen.
- New work follows: grill, prototype, spec, tickets, build, review, look
  back, with a folder under Agents/.
```

**Added (20 Dec 2026)**
- The seen-URL list and the notices are run state, which the tool registry
  allows; this does not break "tools are read-only" (D-041).
- The folder for this work is `Agents/refinance-monitor/`.
- The next decision number is D-051.

## 11. WHAT THIS CHANGES IN THE REPO (needs decision records)

```
- Today a "what if" rate move can only come from the person (D-044,
  run_custom_scenario). A number taken from a trusted article is a second
  source of numbers, with its citation attached.
- The docs say "no live lender rates"; README, vision and the Expo "honest
  limits" must be updated.
- The Monitor's role card and tool list change; the MCP server card says
  tools are closed-world, which live news reading breaks.
```

## 12. SCHEDULE RISK

```
The tracker shows the project one day behind, with screens 4 to 8 and 10
to 12, the 8 demo cases and the live-AI connection still to do. Suggested
thin slice first: one RSS feed (RBI) -> quote-checked number -> Scenario ->
in-app banner, then add email and more sources.
```
