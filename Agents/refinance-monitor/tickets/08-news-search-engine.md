# 08: The news search engine

**What to build:** the Refinance Monitor's "brain": every 15 minutes, read the fixed list of official and newspaper sources, find each rate move with its exact sentence, check it in code, have the engine apply it to the demo borrowers' loans, open cases through the normal route, and show a banner. Plan: [news-search-engine/plan.md](../news-search-engine/plan.md).

**Blocked by:** 05, the live AI connection (D-061)

**Status:** built and tested offline; the live check against the real sites is still to do

- [x] Sources in a config file (29: 17 official, 12 newspaper); a failing source is skipped and logged
- [x] Code filters first: new link, published in the last 7 days, loan-type and rate keywords; the AI only reads what passes
- [x] An article with hidden instructions is dropped and logged (the planted article is stopped)
- [x] Every number has its source link and exact sentence; code checks the sentence, the number, the direction and the loan type
- [x] A rate level becomes a change by subtraction in code; with no earlier figure it is marked LOW CONFIDENCE
- [x] Official sources outrank newspapers; the same move from several sources is one move
- [x] A repo hike and a bank's follow-up are not applied twice (code finds a same-size move within 15 days; D-065)
- [x] The engine applies the move from the data's date: floating loans at their next reset, fixed loans never; fixed loans get a case only for a better switch
- [x] A case opens through the normal route and waits for the person; demo borrowers only
- [x] A banner on the portfolio and loan screens with the engine's figures; the footer says running, partly paused or paused
- [x] Recorded news replays through the same steps and says "Recorded news"
- [x] A market move cannot be given by hand through `POST /api/events`
- [ ] One live check against the real sites, on the live AI
- [x] The SBI-after-RBI double count fixed by widening the rule (D-065): one case and one banner per loan
- [ ] SMS notification (the owner's choice instead of email): provider and phone number to settle

## Comments

Built 20 Dec 2026 (D-062). 31 tests in `tests/news/`. Replayed on the demo model: the planted article stopped, 2 moves, 11 cases (6 since D-065: one per loan), all waiting for approval.
