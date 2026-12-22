# 028. The live AI on the hosted site: pause at the daily limit, the sign-in lock, the demo tour

**Date and day:** 21 December 2026, Day 11
**Pull request:** opened from `claude/tender-rubin-hqs166`

## What changed

- **Pause and continue at the AI's daily limit (D-066).**
  - `llm.AIDailyLimit` passes through the runtime and the fallback client untouched, so a used-up day never switches a case to the demo model.
  - The orchestrator wraps the AI in a `RecordingClient` (`workflow/replay.py`) that records each answer with a fingerprint of its request. At the limit it saves a checkpoint (steps done, route, the answers) and moves the case to the new state `paused` (`workflow/cases.py`).
  - `Orchestrator.continue_paused` replays the saved answers while the requests match, then the live AI takes over.
  - The backend's resumer thread (`backend/app.py`, every 5 minutes with the live AI) continues paused cases, oldest first, as soon as requests are left.
  - The website shows a paused case in its own words on every case page, and an open trace page notices by itself when it continues.
- **Supabase's Postgres for the hosted backend.** `workflow/postgres_store.py` runs the same SQL as the SQLite store (translated: upserts, the `loanpilot` schema, placeholders) and reconnects when the pooler drops an idle connection. `open_store` picks it when `LOANPILOT_DATABASE_URL` is set. The day's AI request count is stored there too, so a restart does not reset it.
- **The sign-in lock (D-067).** `3d-website/host_api.py` checks the Supabase token on every `POST /api/*`; the site sends it (`auth.js` `accessToken`, `api.js`). A refusal says why in plain words and carries the CORS headers, so the page can show it.
- **The demo tour (D-068).** `3d-website/site/js/tour.js`, a button in the top bar and the menu.
- **The demo model's wording.** "My proposal: <option>." for every kind of decision, plus "I left out <option>: <the engine's reason>." The engine's note on a prepayment bigger than the savings now shows the amount in rupees with Indian grouping and no doubled full stop.
- **Switching borrower** forgets the previous borrower's loan and case, so Loan, Rules and Trace never show someone else's.
- `render.yaml`: `LOANPILOT_PROVIDER` is `gemini`, the Supabase URL and publishable key are set, `LOANPILOT_DATABASE_URL` is typed in Render's dashboard, and the build installs the `host` extra (psycopg).

## Why

The owner moved the site from the demo model to the live AI (Gemini's free tier, 500 requests a day) and set the rule for the limit: the case must stop where the limit ends, save everything as a checkpoint and continue from there when the limit is back. With the live AI on, the backend had to stop strangers from spending those requests. The demo tour was asked for to show the project quickly.

## How to reproduce

- `python3 -m pytest -q`: the whole suite. `tests/workflow/test_pause_and_continue.py` pauses each kind of case at every possible request and checks that the continued case ends with exactly the same proposal and asks the AI exactly as many times as a run with no pause.
- The Postgres tests run when `LOANPILOT_TEST_DATABASE_URL` points at a Postgres database (they were run on a local Postgres 16).
- `bash 3d-website/tests/run_check.sh`: the every-button browser check, with the paused case (PA1 to PA6) and the tour (TO0 to TO14).

## Result

- 1,403 tests pass, the Postgres ones included; the browser check passes 199 of 199.
- Not yet done, because they need the Gemini key in Render: re-recording the "Try it" runs on the live AI, and a live run of a whole case on the hosted site.
