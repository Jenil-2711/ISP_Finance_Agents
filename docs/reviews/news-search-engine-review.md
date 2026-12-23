# Independent review: the news search engine

**23 December 2026.** A fresh reviewer who had not written the code tried to break it, with a fake network and a scripted AI. Ten findings, each reproduced by a script. All ten are fixed, with tests in `tests/news/test_news_review.py`. The rule chosen each time: **when a number is not clear, there is no notice**.

| # | Severity | What went wrong | Now |
|---|---|---|---|
| 1 | High | One article with the document markers in it, or one malformed link, stopped every check for up to 7 days and lost good news read beside it | Contained to that article or source. An article is marked as read only after its numbers are used |
| 2 | High | A new repo move, told again more than 7 days later, was applied a second time | The engine's own moves of the last 120 days count as known, like the data's (D-069) |
| 3 | High | News on a page without a feed (17 of the 29 sources) was lost if the AI was unavailable at that moment | It stays "new" until it has been read |
| 4 | High | After a "verify you are human" page, the usual page's old text counted as today's news | A page unlike its last copy is a failed read. After an hour it becomes the new baseline, with nothing on it treated as news |
| 5 | High | 7.90% at one bank, then 7.50% at another, became a "0.40 cut"; a range opened two cases per loan | A level is subtracted only from the same line of the same bank's page. A range gives no notice. One published level per loan type in 7 days |
| 6 | High | Forecasts, "did not raise", moves of past years and the reverse repo rate passed the checks | Refused by code, and the AI is told to leave them out |
| 7 | Medium | Rates in tables were thrown away, so a bank's rate table never gave news | A table row is one line: label and rate together |
| 8 | Medium | A bank's rise read before the repo rise it followed was counted twice | Repo moves are applied first, and the follow-up rule (D-065) works in both orders |
| 9 | Medium | "25-bps hike" and "cut … for loans up to Rs 30 lakh" were refused | Understood |
| 10 | Low | Two runs at once could erase each other's spending; a day already at its cap still made calls | Spending is added in one step; no call is made at the cap |

Also fixed: text hidden from people with styling is no longer read.

## Good to know

- **After the update, the first check of each page source only saves a new baseline.** Pages are now cut into lines differently, so old copies are not compared.
- **The checks are stricter, so some real news is missed**, for example a true sentence with "could" or "not" in it. A missed notice is safer than a wrong one.
- **Not changed:** two articles about the same bank's rise, more than 7 days apart, can still give a second case. The 7-day window is the owner's choice (D-065).
- **Not used:** `backups` in `sources.json` is read but nothing uses it.
- **Not checked here:** the live sites themselves and the live AI's reading of them.
