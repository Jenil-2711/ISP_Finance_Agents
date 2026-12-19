# 018. Screens 1 to 3: portfolio, loan detail, event simulator

**Date and day:** 19 December 2026, Day 9
**Pull request:** none yet

## What changed

- **The first three screens of the website** (`index.html`, `app.js`, `charts.js`, `format.js`, `style.css`), served by the backend at `/`. **All the screens' code lives in one new folder, `src/loanpilot/screens/`**, with a README listing which file is which screen; screen 9's page (`confirm.html`) was moved into it from `agents/document_reader/web/`. One page, plain JavaScript, no build step, no libraries, nothing loaded from the internet (D-050).
  - **Screen 1, portfolio:** pick a borrower (the eight demo cases as cards, a dropdown, or any id); income, EMI burden, spare money, savings, the engine's affordability check, rate-reset warnings and the loans table.
  - **Screen 2, loan detail:** the rate as benchmark plus spread (8.45% = repo rate 5.50% + spread 2.95%, then the next reset), EMI, balance, months left (171 for DC05), interest paid, the approved plan if there is one, and three charts (balance over time, interest against principal, EMI against tenure).
  - **Screen 3, event simulator:** the real benchmark changes the engine found, each with an Analyse button; income change; bonus (the expected return is asked for and never assumed); switch or stay for a loan; which loan first; a link to the upload screen; and a list of the cases started.
- **Engine and backend:** `LoanPilotService.rate_story` (benchmark at the last reset, spread, rate, next reset, next rate; proved coherent on all 1,483 loans), the rate story in the loan and borrower endpoints, `GET /api/benchmark-changes`, the page routes, and an allow-list for `/static`. The Document Reader's screen moved to `/upload`, and its page file into `screens/`.
- **Screen 9 joined the website** (a follow-up, 19 Dec): the top bar and footer are now one shared piece (`shell.js`, `shell.css`) that the portfolio, loan and simulator pages and screen 9 all use. On screen 9 the bar remembers the borrower and the loan you were looking at, its picker opens that borrower's portfolio, and Portfolio, Loan and Events lead back into the website. The Document Reader's small app, run on its own, serves the same page without the bar and asks for no other file. While testing it on a phone I also fixed an existing flaw in screen 9: its "Try a hard case" dropdown made the page scroll sideways.
- **Display rules kept in code and tested:** every figure is the engine's own text; ₹ and Indian digit grouping work on the text, so no digit can be lost; the page does no arithmetic on money; the charts label only with the engine's text; text from the server is escaped.
- **Checked in a real browser** (Chromium) at a laptop and a phone size: 50 checks pass (`scripts/check_screens.js`). Looking at the screenshots found four problems the checks had not: a crushed table, unreadable phone charts, a noisy chart and numbers touching the card edges. All fixed.
- Tests: 27 new in `tests/backend/test_screens.py`; three deliberate breakages were each caught.

## Why

Plan item 6 (screens 1 to 3), L6 Saturday 19 December. The backend already served the data; these pages are the first the person can see besides the upload screen.

## Honest limits

- The pages show demo-mode cases (a scripted stand-in), because no AI key is set.
- Screens 4 to 8 and 10 to 12 are not built: a case started here can be seen only as a state and a recommendation; the trace, comparison and the approve, change and reject buttons come next.
- The browser check is a script run by hand, not part of `pytest`.
- Looked at on one laptop size and one phone size only; not yet on a second browser.

## How to reproduce

```bash
pip install -e ".[dev,web,mcp]"
python3 -m pytest -q
uvicorn loanpilot.backend.app:app --port 8766      # then, in another terminal:
node scripts/check_screens.js http://127.0.0.1:8766
```

## Result

All tests pass; the browser check passes 50 of 50.
