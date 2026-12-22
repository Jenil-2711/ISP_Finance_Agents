# 032. LoanPilot Help: a help chat for signed-in people

**Date and day:** 22 December 2026, Day 12

## What changed

- `src/loanpilot/help/guide.md`: the help guide, the only source of answers: every page, button, case state, agent, rule and limit of LoanPilot, and the loan words it uses.
- `src/loanpilot/help/assistant.py`: finds the guide sections closest to a question, refuses off-topic questions in code (no AI call), masks personal details, refuses orders aimed at the AI, asks Gemini to answer only from those sections (or say REFUSE), and drops any answer with a number it was not given. In demo mode the closest section is the answer.
- `backend/app.py`: `GET /api/help` (the person's own chat), `POST /api/help` (a question), `POST /api/help/clear`. Every one needs a checked login. Each person gets 30 questions a day; messages older than 3 months are deleted on every visit.
- `workflow/sqlite_store.py`: the table `help_messages` (SQLite and Postgres), masked.
- `3d-website/site/js/help.js`: the Ask LoanPilot button and panel, shown only with a real login, never in the preview or on the login page.

## Why

The owner asked for a small help chat inside the app, for signed-in people only, answering questions about the app and nothing else, with each person's history kept for 3 months.

## How to reproduce

`python3 -m pytest -q tests/help`, `3d-website/tests/test_host_api.py` and `bash 3d-website/tests/run_check.sh` (checks HE0 to HE8).
