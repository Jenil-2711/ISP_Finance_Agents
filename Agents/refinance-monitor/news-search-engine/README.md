# The news search engine (inside the Refinance Monitor)

**Date:** 20 December 2026 · **Decision:** D-062 in the [decisions log](../../../project-evolution/decisions.md) · **Ticket:** [08](../tickets/08-news-search-engine.md) · **Status:** built and tested offline; **not yet run against the live sites**

The news search engine is **not a new agent**. It is the Refinance Monitor's "brain": it watches real news for anything that could change a borrower's loan, matched to the loan type (car-loan news for a car loan, home-loan news for a home loan, and the same for education, personal and business loans). It needs the live AI connection.

The news is real; the loans and rates it is applied to are the made-up frozen data.

## What is in this folder

| File | What it is |
|---|---|
| [plan.md](plan.md) | The owner's plan, as given (purpose, how it works, number types, sources, timing, what the user sees, failures, demo fallback). Two lines in it are out of date: the next decision number is D-062, not D-051, and the screens, demo cases and live AI it calls "still to do" were done by 20 Dec |
| this README | What was built, how it differs from the plan, the open decisions and the honest limits |

## How it works

Every 15 minutes, inside the web server (`backend/news_routes.py`):

1. **Read every source** in `src/loanpilot/news/sources.json`: 29 sources, 17 official (RBI, the Department of Financial Services, PIB Finance, JanSamarth, NHB, SIDBI, the SBI, HDFC and ICICI rate pages) and 12 newspaper feeds and pages. A failing source is skipped and logged; the others carry on. Pages with no feed are compared with the last copy.
2. **Code filters first** (`news/checks.py`): a new link, published in the last 7 days, with loan-type and rate keywords. The AI is called only on what passes, which keeps the checks inside the cost caps and Gemini's free request limit.
3. **Hidden instructions are screened** before the AI sees anything; such an article is dropped and logged.
4. **The live AI reports each number with its exact sentence** (`news/read.py`). It does no arithmetic.
5. **Code checks every number** (`news/checks.py`): the sentence is in the article, it contains the number, it says the direction, and the loan type matches. A rate level becomes a change by subtraction in code, against the same source's previous figure; with no earlier figure it is marked LOW CONFIDENCE. Official sources outrank newspapers; the same move reported by several sources within 7 days is one move.
6. **The engine applies the move** (`engine/market_move.py`) from the data's date (11 Dec 2026), never back into history. A floating loan (repo, MCLR or a lender's reference rate) gets it at its next reset. A fixed loan never moves; it gets a case only if the engine finds a switch that is now better. Moves are market-wide: real banks are not mapped to the 16 made-up lenders.
7. **A case opens through the normal route** (Monitor, Scenario, Planner, Explainer, the number check) and waits for the person. Only the demo borrowers' loans get automatic cases.
8. **The person sees a banner** on the portfolio and loan screens: "A better option may exist for your loan, because of this change", with the engine's figures, the source's link and its own sentence, and a link to open the case. The footer shows the news status.

## Built and checked

| Part | Where |
|---|---|
| Sources, reading feeds and pages | `src/loanpilot/news/sources.json`, `news/fetch.py` (needs `httpx` and `feedparser`, in the `web` extra) |
| The AI's reading and the injection screen | `news/read.py` |
| Code checks (filter, quote, number, direction, loan type, follow-up, ranking) | `news/checks.py` |
| Seen links, previous figures, notices, source health | `news/store.py` (run state in the same SQLite file, D-041 allows it) |
| The check itself and the replay | `news/engine.py` |
| Applying a move | `engine/market_move.py`, with small additions to `engine/monitor.py`, `engine/offers.py`, `service.py` |
| Routes, the 15-minute loop, the footer status | `backend/news_routes.py`: `GET /api/news/status`, `GET /api/news/notices`, `POST /api/news/notices/{id}/dismiss`, `POST /api/news/check`, `POST /api/news/replay` |
| Banners and footer | `screens/app.js`, `shell.js`, `shell.css`, `style.css` |
| Recorded news (the Expo fallback and test fixtures) | `news/recorded/articles.json`: excerpts of the RBI repo hike (7 Oct 2026) and SBI's home-loan rise (Business Today), plus one clearly labelled **planted** article |
| Tests | `tests/news/test_news_engine.py`, and `test_news_review.py` for the [independent review of 23 Dec](../../../docs/reviews/news-search-engine-review.md) (no network, no key) |

**Replayed with the demo model (20 Dec):** the planted article was stopped by the hidden-instruction check; the RBI and SBI moves went through the engine. Since D-065 the SBI rise is recognised as a follow-up of the RBI hike, so each of the 6 affected demo loans gets **one** case and one banner (it was 11 cases, with duplicates, before), all reaching "waiting for approval". Full suite: 1,359 passing (the one failure, a scanned-letter test, needs the optional OCR engine installed).

## Differences from the plan, and choices made

| Plan | What was built | Why |
|---|---|---|
| Banner **and** email | **Banner only** | The owner's choice. Email needs a mail service and a team address in `.env`; still to decide |
| The AI is Haiku | **The chosen live AI** (Gemini free tier today, Claude later), directly, never the demo fallback | D-061 moved the live AI to Gemini; a real article must never be "read" by the scripted stand-in |
| Repo hike plus a bank's follow-up must not count twice | A bank's move is a follow-up when **code finds a repo move of the same size and direction up to 15 days before**; the AI's "cites a repo move" is recorded but no longer required (D-065) | The owner widened the rule on 20 Dec: real articles often don't say the bank follows RBI |
| (not in the plan) | The same move from several sources within 7 days is **one move** | Otherwise every newspaper would open new cases |
| (not in the plan) | "News check partly paused" after a source fails **4 checks in a row** (one hour); `LOANPILOT_NEWS_FAIL_LIMIT` | A number the plan left open |
| (not in the plan) | An RBI repo move does **not** shift fixed offers; only a loan-type move does | A repo move reaches floating loans through their benchmark |
| (not in the plan) | A repo level with no earlier figure is compared with **the data's repo rate**, not the person's loan rate | A repo level is not a loan rate |
| Shared caps | The news check uses the **same per-run and per-day caps** as the cases | The owner's choice |
| (not in the plan) | `POST /api/events` **refuses a market move given by hand** | Only the news engine, after its code checks, may start a case with one |
| With no AI key | The check is **paused** and the footer says so; the recorded news can still be replayed | The plan says the news engine depends on the live AI |

## Decisions (20 Dec, D-065)

1. **Double count: fixed by widening the rule.** The Business Today excerpt doesn't say SBI's rise follows the RBI hike; under the old rule LN00002, LN00004, LN00005 and LN00007 got two cases each and LN00001 two banners. Now code alone matches a same-size move within 15 days. The cost: a bank's own rise of the same size in that window is taken as the follow-up and not applied to repo-linked loans again.
2. **The four choices** marked "not in the plan" are **confirmed** as they are.
3. **Notification:** the **banner** for the Expo; an **SMS** to the person's phone (not email) comes after the Expo. The borrowers have no phone numbers (the data holds no personal details), and SMS in India needs a paid provider and usually TRAI DLT registration.

## Honest limits

- **Not yet run against the live sites.** The build machine could not reach RBI or the newspapers; the recorded articles were copied through a browser. Some sites may block automated reading.
- Recorded news is excerpts only (the opening paragraphs).
- The news is real; the loans and rates it is applied to are made up.
- Published bank rates are "starting from" figures, not the rate a given person would get; that is why a level with no earlier figure is marked LOW CONFIDENCE.
- On Gemini's free tier the news check shares the day's 500 requests with the cases.

## Run it

```bash
pip install -e ".[dev,web,mcp]"
python3 -m pytest -q tests/news
uvicorn loanpilot.backend.app:app --port 8000
```

With no key the footer says "News check paused". To see the banners, replay the recorded news (add `"planted": true` to show the hidden instruction being stopped):

```bash
curl -X POST localhost:8000/api/news/replay -H 'content-type: application/json' -d '{"planted": true}'
```

With a live AI set (see [the Gemini guide](../../../Project-architechture/gemini-live-ai/TESTING-GUIDE.md)), the check runs every 15 minutes on its own, and `POST /api/news/check` runs one now. `LOANPILOT_NEWS_INTERVAL_MIN` and `LOANPILOT_NEWS_FAIL_LIMIT` change the interval and the failure limit.
