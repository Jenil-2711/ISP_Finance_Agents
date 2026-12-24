# LoanPilot: the 3D website

The final Expo website for LoanPilot, built on 20 December 2026. It does everything the old prototype does, with the same API, the same backend, the same database and the same buttons, in the look of the approved Motion Site reference: a black page, Playfair and Inter, a 3D sphere you can turn, a 3D intro, and a login first.

This folder is in the repository (merged into `main` on 21 December 2026, pull request 45). The repository's own code is unchanged by it.

## What is in this folder

| Path | What |
|---|---|
| `site/` | **The website.** Plain HTML, CSS and JavaScript, no build step. This folder is what gets deployed |
| `site/js/config.js` | **The only settings:** `SERVER`, `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY` (see below) |
| `serve_site.py` | Runs the site on your laptop on top of the real backend: new site at `/`, old site at `/classic` |
| `host_api.py` | The same, plus CORS, for the always-on backend on Render that the Vercel site calls (see **Put the backend online**) |
| `tests/test_contract.py` | Checks the site calls exactly the API the old prototype calls (29 paths), and that each exists in the backend |
| `site/js/tour.js` | The **Demo tour**: ten steps over the real pages (D-068) |
| `tests/check_site.js`, `tests/run_check.sh` | The every-button browser check: 199 checks against the real backend |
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
- Supabase email and password, with the person's name (required at sign-up), or **Continue with Google** (see "Google sign-in" below).
- If your project asks new users to confirm their email, the page says so after sign-up.
- The login decides who sees the pages. On the hosted backend it also decides who can start a case, read a letter or decide (the sign-in lock, D-067); on your laptop the API stays open.

## The pages
- **Splash**, then the **login page**, which also tells a passer-by what LoanPilot is: pitch, real screens, team, Try it.
- After sign-in, a **3D intro**: 1,000 points of light, one per synthetic borrower, gather into a ring. Skip is offered; it is off under reduced motion.
- **Portfolio sphere (home):** 21 real screens of the 8 demo borrowers' cases.
  - Drag, scroll closer, grid view.
  - A card opens that borrower's live portfolio.
- **Nothing is ever greyed out.** Every menu item, every page of a case and every button works. With no borrower, loan or case chosen yet, Loan, Rules, Events and Trace open a page that says so and offers the real choices (the demo borrowers, that borrower's loans or cases). A button that does not apply says why in its own words (one loan cannot be compared, a proposal the engine did not verify cannot be approved, a letter with a missing detail cannot be confirmed). The safety rules are unchanged, and the server enforces them too.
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
  - **Team:** people, repo, slides, one-pager, emails.
- **Demo tour** (the button in the top bar, or in the menu on a phone): ten steps over the real pages for showing someone the project in a few minutes. Back, Next, Exit (or Escape) and Auto-play. It points at one part of each page: the borrower, the loan's chart, the rules, the events, the live trace, the explanation, the approval, the letter with a hidden instruction, and Trust. It starts one real switch-or-stay case for the "A switch that pays" borrower only if that borrower has none yet (the card says so first), and it never reads a letter for you: "Read it now" is your button.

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

## Put the backend online (Render, free), so nobody has to run anything

The site on Vercel is only the pages. Every button that shows a borrower, a loan, a chart, a case or a letter asks the backend, and until now the backend ran only on the laptop that started `uvicorn`. That is why the site worked on the first laptop and showed error pages on the second. The fix is to run the backend once, online, for everyone.

**Why Render and not Vercel for the backend.** Vercel runs Python as short functions that start and stop per request, with a private `/tmp` per copy. The backend needs one process that stays up: a case runs in a background thread after `/api/events` answers, the live trace reads it from a SQLite file, and the list of running cases is kept in memory. On Vercel the case can be frozen when the answer is sent, and the trace can land on another copy that has never heard of it. Render's free plan runs one ordinary, always-the-same process, exactly like the first laptop.

**Once (about 10 minutes):**
1. Sign in at render.com with GitHub. Choose **New → Blueprint**, pick this repository and the branch that holds `render.yaml`. Render reads `render.yaml` and creates the service `loanpilot-api`.
2. When it asks for `LOANPILOT_ALLOWED_ORIGINS`, give your Vercel address, e.g. `https://your-site.vercel.app` (no slash at the end). Paste the Gemini key into `GEMINI_API_KEY` (`LOANPILOT_PROVIDER` is already `gemini`; with no key the app says so and runs the demo model). Paste the Supabase database address into `LOANPILOT_DATABASE_URL` (below). Both are typed only in Render's dashboard, never in a file.
3. Wait for the first deploy (a few minutes), then open `https://loanpilot-api-XXXX.onrender.com/api/health` (your address is on the service's page). It should say `"status": "ok"`.
4. `site/js/config.js` already points at the team's backend, `https://loanpilot-api-kdad.onrender.com`, whenever the page is not opened on this computer (on `localhost` it keeps using the local backend, so `serve_site.py` and the tests are unchanged). If the Render address ever changes, change it there, and redeploy the site.

Every push to that branch redeploys the backend by itself.

**The database address (`LOANPILOT_DATABASE_URL`), once.** In Supabase: open the project, press **Connect** at the top, choose **Session pooler**, and copy the URI (it starts with `postgresql://postgres.` and ends with `.pooler.supabase.com:5432/postgres`). Put the database password where it shows `[YOUR-PASSWORD]` (Project Settings → Database, where it can be reset) and paste the whole line into Render. Use the session pooler, not the direct connection: Render cannot reach the direct one. The backend makes its own tables, in a schema called `loanpilot` that the website's key cannot read.

**When the AI's daily limit runs out (D-066).** Gemini's free tier allows 500 requests a day, and the day starts at midnight Pacific time (13:30 in India). A case that meets the limit is not moved to the demo model: it stops where it is, saves everything done so far as a checkpoint, and every page of that case says it is paused. When the limit resets, the backend continues it by itself from the checkpoint, oldest first. Nothing is decided while it waits.

**Sign-in lock (D-067).** With the Supabase URL and publishable key set in `render.yaml` (they are), the backend accepts a new case, a letter or a decision only from a signed-in person. Looking at borrowers, loans and cases needs no sign-in. The pages served by the backend itself (the classic screens) have no login, so on Render they can look but not start anything.

**What the free plan means at the Expo:**
- **It sleeps after 15 minutes with no visitors**, and the first visit after that waits about a minute while it wakes. Open the site a few minutes before people arrive, or have a free uptime checker (for example UptimeRobot) open `/api/health` every 10 minutes. 750 free hours a month covers one service running all month.
- **Its disk is wiped when it sleeps, restarts or redeploys.** With `LOANPILOT_DATABASE_URL` set, the cases, their checkpoints and the day's AI count are kept in Supabase and survive that; without it they start again from empty. The 1,000 borrowers and their loans are in the code and always come back.
- **Scanned photos of letters are not read** (the OCR engine is 460 MB, more than the free plan's 512 MB of memory). The page says so and asks for a text-based PDF; the sample letters and text PDFs work.
- **Starting anything needs a signed-in person** (the sign-in lock above), so the 500 requests a day are spent only by people with an account.

**How it was checked (21 Dec 2026):** `3d-website/tests/test_host_api.py` (CORS for the Vercel address, a preflight, an unlisted address refused, a case and its live trace across addresses); and a real browser with the site on one address and the backend on another, started with Render's exact command: portfolio, loan charts, rules, a rate-change case with its live trace, Approve saved, a sample letter read, Try it. 10 of 10 pass, no failed requests. The backend starts in about a second and uses about 90 MB of memory.

## Google sign-in (switch it on once)

The site's **Continue with Google** button works once Google is switched on in Supabase. Until then it says so and email and password work as before.

1. **Google Cloud** (console.cloud.google.com): create a project, then **APIs & Services → OAuth consent screen**: choose External, fill in the app name (LoanPilot) and a support email, and save.
2. **APIs & Services → Credentials → Create credentials → OAuth client ID**: type **Web application**. Under **Authorized redirect URIs** add `https://yrlmwzrolbepwiqtfldc.supabase.co/auth/v1/callback`. Create, and copy the **Client ID** and **Client secret**.
3. **Supabase → Authentication → Sign In / Providers → Google**: switch it on, paste the Client ID and Client secret, and save.
4. **Supabase → Authentication → URL Configuration**: Site URL `https://ispfinanceagents-site.vercel.app`, and add the same address under **Redirect URLs**.

The client secret is typed only in Supabase, never in this repository or in chat.

## Your own page, and the demo (D-070, D-085)

- **Signed in:** a sphere of 21 general windows. A window whose detail is in your letter, loan or cases shows yours (green), in its own place; the rest stay general. Nothing of the demo shows. The backend knows whose is whose by the login's account id only, after Supabase has checked the login (`host_api.py`), and shows your loans and cases to nobody else.
- **The demo** (**See the demo**, or **Demo tour**; no login needed): the demo borrowers, their cases and the sample letters. **Exit demo** goes back to your own page, or to the login page. Starting a case or reading a letter still needs a sign-in.
- **A laptop with no accounts** (`serve_site.py`) and the preview without login always show the demo.
- Checked by `tests/run_own_account.sh` (57 checks).

## LoanPilot Help (D-073)

The **Ask LoanPilot** button (bottom right) opens a help chat for signed-in people only: it never shows in the preview without login. It answers questions about using LoanPilot and its loan words from the project's own help guide (`src/loanpilot/help/guide.md`), can say where your own cases stand, and politely refuses anything outside the app. Each person can ask 30 questions a day; it uses the same free Gemini requests as the agents. The chat is kept under your account, visible only to you, and each message is deleted 3 months after it was written; **Clear history** deletes it at once. To change what it knows, edit the guide: every answer comes from it.

## Reading letters of any layout (D-072, D-084)

**On since 23 December (D-084), on the live website too.** A loan letter from any bank, as a PDF with selectable text, is shown with whatever details could be read; the rest are boxes for the person to fill in, and Confirm stays locked until every detail is settled. **Photos and scanned PDFs** still need the OCR engine, which Render's free plan (512 MB of memory) cannot run: there the Upload page says so before a file is chosen. `LOANPILOT_LAYOUT_RESTRUCTURE=0` switches the layout reading (D-072) off.

## Before the Expo: three reminders
1. **Fill in `site/js/config.js`** with your Supabase URL and publishable key.
2. **Put the backend online** (above). `SERVER` in `site/js/config.js` already holds its address, and Render's `LOANPILOT_ALLOWED_ORIGINS` must hold the Vercel address.
3. The QR box on the Team page was removed (22 Dec): a visitor is already on the site. Put a QR code on the printed one-pager instead if one is wanted.
