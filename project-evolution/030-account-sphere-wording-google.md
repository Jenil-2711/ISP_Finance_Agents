# 030. Your own sphere, Google sign-in, a catchier landing page and the new wording

**Date and day:** 22 December 2026, Day 12
**Pull request:** opened from `claude/tender-rubin-hqs166`

## What changed

- **The sphere shows whose it is (D-070).** `host_api.py` now also tells the app who is asking on a read that carries a login (after Supabase has checked it; a refusal or an unreachable login service simply means "not known"). The backend records the account id on each case started (`POST /api/events`) and each letter confirmed (`POST /api/{session}/confirm`, its loan terms only) in a new table `owned`, in SQLite and in Postgres. `GET /api/me` returns that person's own cases and letters. `site/js/sphere.js` floats them first (green cards that open the case), fills the rest with 21 general cards of what LoanPilot can do, and shows the demo screens only in demo mode or the preview.
- **Sign-up and sign-in.** The name is required. **Continue with Google** uses Supabase's Google provider; it needs switching on once in Google Cloud and Supabase (`3d-website/README.md`, "Google sign-in").
- **Wording (D-071).** "Educational project, not financial advice" is gone from both sites and from the explanation's closing line; "made up" is now "synthetic". The demo-case records and the recorded "Try it" runs carry the new closing line.
- **How it works.** Each agent's box is larger and says what it reads, what it does step by step and what it can never do; the ring's cards carry the one-line job.
- **Team.** The QR box is removed.
- **The landing page.** An eyebrow line, three quick wins (a rate rise, a bonus, a better offer), the real screens in a glowing showcase with floating badges, and a row of facts.
- **No env file was ever pushed.** Only `.env.example` (empty values) is in the repository, and `.env` and `.env.*` are already in `.gitignore`.

## Why

The owner's list of changes on 22 December.

## How to reproduce

`python3 -m pytest -q`; `bash 3d-website/tests/run_check.sh` (the sphere checks SP1 to SP4 use the live-mode test server and its test accounts).
