# Screens

Every page of the LoanPilot website lives in this folder. They are plain HTML, CSS and JavaScript: no build step, no libraries, nothing loaded from the internet, so the website works with no network. The backend serves them (`uvicorn loanpilot.backend.app:app`); wireframes are in `docs/wireframes/` and the screen list is in `docs/Design/screens.md`.

| Screen | Where | File | Status |
|---|---|---|---|
| 1 Portfolio home | `/` (`#/portfolio/<borrower>`) | `app.js` (with `index.html`, `style.css`) | Built |
| 2 Loan detail | `/` (`#/loan/<loan>`) | `app.js`, `charts.js` | Built |
| 3 Event simulator | `/` (`#/events/<borrower>`) | `app.js` | Built |
| 9 Upload a letter and confirm | `/upload` | `confirm.html` (with the shared bar) | Built |
| 4 Live agent trace | `/` (`#/trace/<case>`) | `cases.js`, `case-logic.js` | Built |
| 5 Scenario comparison | `/` (`#/scenarios/<case>`) | `cases.js`, `charts.js` (`hbars`) | Built |
| 6 Refinance view | `/` (`#/refinance/<case>`) | `cases.js`, `charts.js` (`breakeven`) | Built |
| 7 Explanation panel | `/` (`#/explanation/<case>`) | `cases.js` | Built |
| 8 Approval | `/` (`#/approval/<case>`, and a compact bar on every case page) | `cases.js` | Built |
| 10 Rules panel | `/` (`#/rules/<loan>`) | `app.js` | Built |
| 11 and 12 as pages of their own | | | To build (hand-over states are on the trace page; the disclaimer is in the footer of every page) |

**The bar and footer every screen shares** (`shell.js`, `shell.css`): the top bar (Portfolio, Loan, Rules, Events, Trace, Upload a letter, and a borrower picker; Trace opens the last case) and the footer (not financial advice, all data made up, and whether the agents run on the demo model or the live AI). It remembers the borrower and the loan between pages, so the bar works the same everywhere. A screen gets it with one line, `Shell.mount({ active: '...' })`. Screen 9 gets it when the backend serves it at `/upload`; the Document Reader's small app, run on its own, serves the same page without the bar and asks for no other file.

**The five case pages** (`cases.js`, with the pure logic in `case-logic.js`, which a Node test runs) share a case header and a sub-menu (Trace, Scenarios, Refinance, Explanation, Approval; a page the case has no data for is greyed out). While a proposal waits, a compact approval bar is fixed to the bottom of each; the full decision is on the Approval page. The trace is live (server-sent events, with reconnection); a hand-over shows why it stopped, a form for what only the person can give, and Resume. Every amount is in rupees. Check them in a real browser with `node scripts/check_case_screens.js` (see the top of that file; `scripts/serve_fixtures.py` runs a server whose borrowers are rigged to fail in different ways).

Shared helpers: `format.js` writes the engine's figures as ₹ with Indian digit grouping and dates like "18 Feb 2027" (it changes how a figure is written, never its value); `charts.js` draws the charts as plain SVG and labels them only with the engine's own text.

## Rules every screen keeps

- Every figure is the engine's own text. A page never adds, subtracts or multiplies money (a test enforces this).
- Text from the server is always escaped before it is shown.
- A failure shows a clear message, never a blank screen.
- Nothing is requested from the internet (a test enforces this).

## Adding a screen

Put its files here, call `Shell.mount` so it has the shared bar and footer, add its name to `STATIC` in `src/loanpilot/backend/app.py` if it is a script or style file, and add a row to the table above. Re-check the pages in a real browser with `node scripts/check_screens.js` (screens 1 to 3 and 9) and `node scripts/check_case_screens.js` (screens 4 to 8). `node scripts/check_demo_cases.js` drives the eight demo cases (`demo-cases/`) through every screen.
