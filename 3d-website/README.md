# LoanPilot: the 3D website

The final Expo website for LoanPilot, built on 20 December 2026. It does everything the old prototype does, with the same API, the same backend, the same database and the same buttons, in the look of the approved Motion Site reference: a black page, Playfair and Inter, a 3D sphere you can turn, a 3D intro, and a login first.

This folder is in the repository since 21 December 2026 (PR #45). `site/js/config.js` is committed with `PASTE-HERE` placeholders: put the real Supabase values only in the copy you deploy.

## What is in this folder

| Path | What |
|---|---|
| `site/` | **The website.** Plain HTML, CSS and JavaScript, no build step. This folder is what gets deployed |
| `site/js/config.js` | **The only settings:** `SERVER`, `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY` (see below) |
| `serve_site.py` | Runs the site on your laptop on top of the real backend: new site at `/`, old site at `/classic` |
| `tests/test_contract.py` | Checks the site calls exactly the API the old prototype calls (29 paths), and that each exists in the backend |
| `tests/check_site.js`, `tests/run_check.sh` | The every-button browser check: 166 checks against the real backend |
| `recreation/index.html` | The approved recreation of the Motion Site reference |
| `notes/` | The decks' notes, the guidelines and the site structure (`05-site-structure-final.md` is the plan this was built from) |

## Run it on your laptop

From the repository root:

```bash
pip install -e ".[dev,web,mcp,ocr]"
```

```bash
python3 -m uvicorn serve_site:app --app-dir 3d-website --port 8000
```

Open http://127.0.0.1:8000/. With no AI key the agents run on the labelled demo model. For live Gemini, set `LOANPILOT_PROVIDER=gemini` and `GEMINI_API_KEY` before starting (Project-architechture/gemini-live-ai/TESTING-GUIDE.md).

While the Supabase keys are not set, the login page offers **Preview without login (setup only)**. That button disappears by itself once both keys are filled in.

## The three settings (`site/js/config.js`)

| Setting | Meaning |
|---|---|
| `SERVER` | Where the API is. Blank means "the server that sent this page", as the old site did (that is how `serve_site.py` works). If the site is hosted somewhere else (Vercel), put the backend's full address here, with no slash at the end |
| `SUPABASE_URL` | Your Supabase project URL, e.g. `https://abcd1234.supabase.co` |
| `SUPABASE_PUBLISHABLE_KEY` | The publishable key (`sb_publishable_…`, or the older "anon" key). Made to be visible in a web page. **Never** the secret key |

**Login:**
- Supabase email and password, with an optional name.
- If your project asks new users to confirm their email, the page says so after sign-up.
- The login decides who sees the pages, and every API call carries the person's sign-in token.
- **The login check on the server (D-067):** start the backend with `LOANPILOT_SUPABASE_URL` and `LOANPILOT_SUPABASE_PUBLISHABLE_KEY` set (the same two values as `config.js`) and the API then answers only signed-in people; `/api/health` stays open. Leave both unset on a laptop to keep it off. The old `/classic` site sends no token, so it works only with the check off.

## The pages
- **Splash**, then the **login page**, which also tells a passer-by what LoanPilot is: pitch, real screens, team, Try it.
- After sign-in, a **3D intro**: 1,000 points of light, one per synthetic borrower, gather into a ring. Skip is offered; it is off under reduced motion.
- **Portfolio sphere (home):** 21 real screens of the 8 demo borrowers' cases.
  - Drag, scroll closer, grid view.
  - A card opens that borrower's live portfolio.
- **Every screen of the old site**, at the same addresses:
  - portfolio, loan with its 3 charts, rules panel;
  - event simulator: rate change, income, bonus, switch or stay, which loan first;
  - live trace with the hand-over forms and Resume;
  - scenarios, refinance, explanation, and approval (Approve, Change, Reject);
  - upload a letter (samples, PDF, photos, hard cases, Edit, I checked it, Confirm, Cancel);
  - disclaimer.
- **New pages:**
  - **Try it:** the 8 demo cases, run live or read as recorded runs.
  - **How it works:** the agents as a 3D ring.
  - **Trust:** the tests and figures, plus a 3D field of 1,483 loans.
  - **Team:** people, repo, slides, one-pager, emails, a QR space.

## How it was checked (20 Dec 2026)
- **Contract test:** the new site calls **the same 29 API paths** as the old site, and all exist in the backend. 4 of 4 pass.
- **Browser check:** **166 of 166 pass, twice in a row, on fresh databases.** It covers every button in section 9 of the structure, the 8 demo cases run live from Try it, hand-overs, failures, the cost cap, a slow live trace, phones from 320 to 430 px, landscape, a tablet, reduced motion, and the server being unreachable.
- **Repository tests:** 1,371 of 1,371 pass. The repository is unchanged.
- **Impeccable design check:** small text and coloured glows were fixed. Two findings were kept on purpose because they come from the approved reference: the Inter font and the "Drag to rotate" line.

**Not tested here, by your decision:**
- live Gemini;
- Supabase sign-in, sign-up and reset (the page, the guard and the preview are tested);
- the Vercel deployment.

**Cannot be shown with the dataset:** a borrower with no open loans. Every one of the 1,000 has at least one, and that screen state is ported unchanged from the old site.

## Before the Expo: two reminders
1. **Fill in `site/js/config.js`** with your Supabase URL and publishable key, and, if the site is hosted apart from the backend, `SERVER`.
2. **Make the QR code** for the site's final address and put it in the space on the Team page (`site/js/views/team.js`, the element with id `qr`).
