# Screens

Every page of the LoanPilot website lives in this folder. They are plain HTML, CSS and JavaScript: no build step, no libraries, nothing loaded from the internet, so the website works with no network. The backend serves them (`uvicorn loanpilot.backend.app:app`); wireframes are in `docs/wireframes/` and the screen list is in `docs/Design/screens.md`.

| Screen | Where | File | Status |
|---|---|---|---|
| 1 Portfolio home | `/` (`#/portfolio/<borrower>`) | `app.js` (with `index.html`, `style.css`) | Built |
| 2 Loan detail | `/` (`#/loan/<loan>`) | `app.js`, `charts.js` | Built |
| 3 Event simulator | `/` (`#/events/<borrower>`) | `app.js` | Built |
| 9 Upload a letter and confirm | `/upload` | `confirm.html` (with the shared bar) | Built |
| 4 to 8, 10 to 12 | | | To build |

**The bar and footer every screen shares** (`shell.js`, `shell.css`): the top bar (Portfolio, Loan, Events, Upload a letter, and a borrower picker) and the footer (not financial advice, all data made up, and whether the agents run on the demo model or the live AI). It remembers the borrower and the loan between pages, so the bar works the same everywhere. A screen gets it with one line, `Shell.mount({ active: '...' })`. Screen 9 gets it when the backend serves it at `/upload`; the Document Reader's small app, run on its own, serves the same page without the bar and asks for no other file.

Shared helpers: `format.js` writes the engine's figures as ₹ with Indian digit grouping and dates like "18 Feb 2027" (it changes how a figure is written, never its value); `charts.js` draws the charts as plain SVG and labels them only with the engine's own text.

## Rules every screen keeps

- Every figure is the engine's own text. A page never adds, subtracts or multiplies money (a test enforces this).
- Text from the server is always escaped before it is shown.
- A failure shows a clear message, never a blank screen.
- Nothing is requested from the internet (a test enforces this).

## Adding a screen

Put its files here, call `Shell.mount` so it has the shared bar and footer, add its name to `STATIC` in `src/loanpilot/backend/app.py` if it is a script or style file, and add a row to the table above. Re-check the pages in a real browser with `node scripts/check_screens.js`.
