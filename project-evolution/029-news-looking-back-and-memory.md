# 029. The news search engine: an article looking back is not a new move, and it remembers what it read

**Date and day:** 22 December 2026, Day 12
**Pull request:** opened from `claude/tender-rubin-hqs166`

## What happened

On the first morning with the live AI, the hosted backend's news check read a real Business Standard article on the minutes of the RBI's December meeting. Two of its sentences looked back at rises already in the frozen data: "The MPC raised the repo rate by 25 bps in October" (the 7 October move) and "the cumulative 75 bps increase" (7 October and 4 December added up). Every code check passed: the quote is in the article, it names the repo rate, the number is in it, and the direction is clear. The only check against the data compared the same size within 15 days, so both sentences went through as new rises.

The result: two new "moves", a case for each of the five demo borrowers on a repo-linked loan for each move (ten cases), and ten banners with wrong figures (LN00001: the next rate shown as 10.15% and 9.65%, where the real answer is 9.40%). The ten cases were cut off by a deploy and handed over; nothing was decided.

## What changed

- `news/checks.py` `already_in_data`: a repo change is already known if it equals one of the data's repo moves, or several in a row added up, taking effect in the 120 days before the article (D-069). `news/engine.py` uses it, and the reason names the moves ("the moves of 2026-10-07 to 2026-12-04, added up").
- `news/store.py` `PgNewsStore` and `open_news_store`: the news engine's tables are kept in the same Postgres database as the cases, in the private `loanpilot` schema, when `LOANPILOT_DATABASE_URL` is set. Before this they were in a SQLite file on the free plan's disk, which is wiped at every restart, so the engine would have read the same articles again, opened the same cases again and spent the AI's requests again.
- `workflow/postgres_store.py`: the news tables are translated like the others; a statement with no rows answers `[]`, as sqlite3 does, and has a `rowcount`.

## How to reproduce

`python3 -m pytest -q tests/news`. `test_an_article_looking_back_at_old_moves_opens_no_case_and_no_banner` feeds the same article and the AI's same two readings through the whole engine: no move, no case, no banner, and the two reasons. It fails on the code before this change. With `LOANPILOT_TEST_DATABASE_URL` set, the same runs on Postgres, including a restart that does not ask the AI again.

## Result

All tests pass. After the deploy, the ten handed-over cases in Supabase were removed by the owner with the SQL in the pull request; the wrong banners went with the old SQLite file.
