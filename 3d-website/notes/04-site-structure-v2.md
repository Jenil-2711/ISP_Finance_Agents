# LoanPilot 3D website: the structure, version 2

> **Replaced by [05-site-structure-final.md](05-site-structure-final.md)** on 20 Dec 2026: build from that file. Hosting and connections are decided after the website is built.

Written 20 Dec 2026, before any code. **It replaces `03-site-structure.md`**, which described a static site that only replays stored runs. The owner's rules since then:

1. **This is the final Expo website, not a show-off demo.** Everything the old website does must work in the new one: every button, the backend, the database, the agents and Gemini. The new one is more beautiful.
2. **Every connection identical to before.** The same API endpoints, the same request and response shapes, the same SQLite database, the same orchestrator, agents and provider switch (`LOANPILOT_PROVIDER`: demo, gemini, anthropic).
3. **Deployment through Vercel, connected to Supabase.** The team does both. The site must be built so that this works.
4. **On Expo day it runs on the team's laptop**, and the site is shown from there.
5. **Login:** simple. Email and password, with an optional name. The team sets up Supabase.
6. **Keep `/classic`** (the old site, untouched) as a fallback, but build so that it is never needed.
7. **Live Gemini tests and the Supabase setup are done by the team.**

The design and the 3D parts (splash, intro, the sphere of borrowers, drag, scroll dolly, grid, lightbox, menu, cursor) are unchanged from version 1. **What changes is underneath: the site is the new face of our real app, not a copy of it.**

---

## 1. The one hard constraint: Vercel and our backend

Our backend cannot simply be put on Vercel as it is. Vercel runs Python as short-lived functions, and our backend needs a server that stays running:

| What our backend does | Why it needs a running server |
|---|---|
| Keeps cases, the trace, decisions, baselines, checkpoints and the person's values in **one SQLite file** | On Vercel, files written by a function are not kept between requests or shared between copies |
| **Runs each case in a background thread** after answering `POST /api/events` | Vercel stops the function once the response is sent |
| **Streams the live trace** (`/api/cases/{id}/stream`, server-sent events, up to a whole case) | Needs a connection held open for the whole case |
| Runs the **news check every 15 minutes** inside the web server | Needs a process that is always on |
| Reads scans with **RapidOCR** (onnxruntime) | A large package for a function bundle |

Making all of that run on Vercel would mean replacing SQLite with Supabase's Postgres and rewriting how cases run and stream. That is not "identical to before", and it is too risky for tonight. Recorded as an after-Expo option.

**So the architecture is two parts, each in the place built for it:**

```
            ┌──────────────────────────── Vercel (the team deploys) ───────────────────────────┐
visitor ──► │  the 3D website: static files (HTML, CSS, JS, fonts, images, three.js, supabase-js) │
            │  login with Supabase Auth (email + password)                                     │
            └──────────────┬───────────────────────────────────────────────────────────────────┘
                           │  the same /api calls as today (fetch + the live trace stream)
                           ▼
            ┌──────────────────────── the team's laptop, Expo day ─────────────────────────────┐
            │  our backend, unchanged: uvicorn loanpilot.backend.app:app                       │
            │  FastAPI · SQLite (.loanpilot/loanpilot.db) · orchestrator · 5 agents · engine   │
            │  Gemini (LOANPILOT_PROVIDER=gemini) or the demo model · OCR · news engine        │
            └──────────────────────────────────────────────────────────────────────────────────┘
```

**How the Vercel page reaches the laptop.** It is one setting, the server address, with three ways to use it:

| Way | How | Who can use it |
|---|---|---|
| **A. A free tunnel (recommended)** | The laptop runs `cloudflared tunnel --url http://localhost:8000` (Cloudflare's free quick tunnel), which gives an `https://….trycloudflare.com` address. The team pastes it once into the site's "Server" field, which is remembered in that browser, or into `config.js` before deploying | The laptop **and visitors' phones** (scanning the QR code) |
| B. The laptop's own browser only | Server address `http://localhost:8000`. Chrome asks once to allow the site to reach this computer's local network: click Allow. Safari may refuse, so use Chrome | Only the laptop |
| C. No Vercel at all | Open `http://localhost:8000/`: the backend serves the very same 3D site itself | Only the laptop: the zero-risk fallback, always available |

**If no server can be reached** (laptop off, tunnel down, or a visitor's phone after the Expo), the site never shows an error page. It switches to **booth mode**:
- the sphere, How it works, Trust and Team stay fully working;
- the portfolios come from a snapshot exported from the engine;
- Try it replays the stored real runs of the 8 demo cases;
- a quiet line says "Live agents are offline right now: showing recorded runs from our engine."

Booth mode is how "never a broken page" holds even away from the laptop.

**Supabase does one job: login.**
- Email and password, with an optional name kept in the user's profile.
- Phone-number login is not used: it needs a paid SMS provider.
- Loans, cases and decisions stay in our SQLite, exactly as before.
- The login decides who sees the pages. The backend's API is not locked by it: that is the "simple, not harsh" login the owner asked for. If the tunnel address is shared publicly, anyone with that address can call the API, as with today's app.

---

## 2. What changes in the backend (the complete list)

Only these four things, each small and each tested. **No endpoint, request, response, database table, agent or provider changes.**

| # | Change | Why |
|---|---|---|
| B1 | `GET /` serves the **new** site's `index.html`; its files are served from one allow-listed folder, `src/loanpilot/site/` | The backend serves the new face |
| B2 | `GET /classic` and `/classic/upload` serve the **old** pages, unchanged (their `/static/...` files keep working) | The fallback |
| B3 | **CORS**, for the Vercel address and the tunnel only. The allowed origins are read from `LOANPILOT_ALLOWED_ORIGINS` (empty means same-origin only, as today). The browser's local-network check is answered for way B | A page on Vercel may call the laptop |
| B4 | `GET /api/health` also says that the server allows the calling site | The site shows "Connected to the LoanPilot server" or booth mode |

The 1,371 existing tests must stay green. New tests are added for B1 to B4.

---

## 3. The journey (unchanged from version 1, made live)

```
open the link (Vercel, or localhost:8000)
  └─ Splash (real loading bar)
       └─ Login (Supabase): pitch, demo loop, team, Try it   ← always first
            └─ Intro (live 3D, ~5 s, Skip)
                 └─ Portfolio home: the sphere of the 8 demo borrowers  ← first page after login
                      ├─ open a card → the borrower's portfolio (live from /api/borrowers/{id})
                      └─ Menu: Portfolio · Events · Upload a letter · Try it · How it works · Trust · Team · About · Sign out
```

The **top bar** keeps the old website's quick items, restyled:
- the **borrower picker** ("B0005");
- **Portfolio**, **Events**, **Trace** (the last case), **Rules**, **Upload**.

---

## 4. Every old screen, its new place, and its buttons

**Routes stay identical to the old site** (`#/portfolio/B0005`, `#/trace/<case>` …), so the demo script, the demo-case READMEs and any saved link still work.

| Old screen | New route (same as old) | Its old buttons and controls, all kept | API calls (unchanged) |
|---|---|---|---|
| Top bar (all screens) | every route | borrower picker with its error message; Portfolio, Events, Trace, Rules, Upload links | `/api/borrowers?demo_only=true` |
| **1 Portfolio home** | `#/portfolio/<borrower>` and the sphere at `#/` | Pick a borrower; the loans table (each row opens the loan); affordability; rate-reset warnings; **news banner "Open the case and decide →" and "Dismiss"**; the list of cases started | `/api/borrowers/{id}`, `/api/news/notices`, `/api/news/notices/{id}/dismiss`, `/api/news/status` |
| **2 Loan detail** | `#/loan/<loan>` | Rate as benchmark plus spread and the next reset; the approved plan; **3 charts** (balance, interest and principal, EMI against tenure); links to Events and Rules | `/api/loans/{id}`, `/api/loans/{id}/charts` |
| **3 Event simulator** | `#/events/<borrower>` | **Analyse this change** (each real benchmark change); income change **Start**; bonus with the **expected-return form (Save)** then **Start**; switch or stay, **Check offers for this loan**; **Which loan first?**, **Start**; the list of cases started | `/api/benchmark-changes`, `/api/facts/investment-return`, `/api/events` |
| **4 Live trace** (and screen 11, hand-over and errors) | `#/trace/<case>` | the live step list (reconnects by itself); **Show / Hide the engine's result** on each tool; cost against the caps; on a hand-over, the form for what only the person can give (**Save**), then **Resume with this** or **Try again** | `/api/cases/{id}`, `/api/cases/{id}/stream` (live), `/api/facts/conversion-fee`, `/api/facts/investment-return`, `/api/cases/{id}/resume` |
| **5 Scenarios** | `#/scenarios/<case>` | the options and what-if tables, the charts, prepay or invest side by side | `/api/cases/{id}` |
| **6 Refinance view** | `#/refinance/<case>` | the verdict, "An estimate: confirm with your bank", cost lines, margin check, **break-even chart** | `/api/cases/{id}`, `/api/loans/{id}/charts/refinance/{offer}` |
| **7 Explanation** | `#/explanation/<case>` | the text with every figure marked as the engine's, the assumptions, what the number check did, the loan ranking | `/api/cases/{id}` |
| **8 Approval** (and the compact bar on every case page) | `#/approval/<case>` | **Approve**; **Change…** (choose an option, give a reason); **Reject…** (a reason); "Saved as your plan" | `/api/cases/{id}/decision` |
| Case sub-menu | on every case page | Trace · Scenarios · Refinance · Explanation · Approval, greyed when a case has no data for one | n/a |
| **9 Upload a letter** | `#/upload` (the old `/upload` address also opens it) | sample letter list, **Read this sample letter**; choose a PDF or up to 5 photos (scanned letters by OCR); the hard demo cases, **Go**; the proof sentence beside each value; **Edit** a value; **I checked it**; **Confirm these details**; **Cancel: don't use this loan**; carry on anyway (explained and refused); **Go back** | `/api/samples`, `/api/read-sample/{n}`, `/api/read`, `/api/read-pages`, `/api/demos`, `/api/demo/{kind}`, `/api/{session}/edit`, `/check`, `/carry-on`, `/confirm`, `/cancel` |
| **10 Rules panel** | `#/rules/<loan>` | what the rules allow against the contract, the deciding rule, the breaches, each rule's verification status | `/api/rules/{id}` |
| **12 About** (disclaimer and privacy) | `#/about` | the full note; linked from every footer | n/a |
| Footer (all screens) | every route | the mode line (demo model or Gemini, and any fallback), the news engine status, the disclaimer link | `/api/health`, `/api/news/status` |

**Total carried over:**
- **28 API calls** and the live trace stream;
- **all 13 old screens and parts** (12 screens, plus the top bar and footer);
- **every button above**.

Before building, a checklist is made from this table. Each line is ticked only when the browser check presses that button on the new site and sees the right result.

---

## 5. New views (from the guidelines), now live

| New view | Route | What is live | Guideline |
|---|---|---|---|
| **Login** | `#/login` | Supabase sign up, sign in, sign out, forgotten password; the optional name shown in the menu ("Signed in as Jenil") | 7, 2 |
| **Portfolio sphere** | `#/` | the 21 card images are real screenshots; the borrower data in the lightbox is **live** from `/api/borrowers/{id}`; "Open full portfolio" goes to `#/portfolio/<id>`, "Start a case" to `#/events/<id>` | 1, 2 |
| **Try it** | `#/try` | pick one of the 8 demo cases. **Run it live** sends the same event as `demo-cases/cases.json` to `/api/events` and opens the live trace: the real agents, the real engine, Gemini or the demo model. In booth mode it replays the stored run. The "Synthetic data, never enter real details" banner always shows | 4 |
| **How it works** | `#/how` | the 3D agent-route diagram; the tools, data and approval point. The tool count and dataset sizes are read from the server when connected | 3 |
| **Trust** | `#/trust` | measured figures with their sources; the live mode and today's AI usage from `/api/health`; known limits; disclaimer | 5 |
| **Team** | `#/team` | people, repo, slides and one-pager downloads, emails, the QR space | 6 |

The details of each view's design (sections 4 to 6 of version 1) stay as written there. That covers the login page, the intro, the lightbox portfolio, the 21 cards, How it works, Trust and Team.

---

## 6. Front-end files

```
src/loanpilot/site/              the new website: served by the backend at /, and deployed as-is to Vercel
  index.html                     splash, intro, login, the views, lightbox, menu, top bar, footer
  css/site.css
  js/config.js                   the 3 settings the team fills in: SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY, SERVER (blank = this page's own server)
  js/api.js                      every /api call in one place, the same paths and bodies as the old screens; connection check; booth-mode switch
  js/auth.js                     Supabase login and the guard
  js/router.js                   the hash routes (the old route names)
  js/sphere.js                   the reference's sphere, grid and lightbox
  js/intro.js                    the three.js intro and the login background
  js/screens/                    portfolio.js, loan.js, events.js, case.js (trace, scenarios, refinance, explanation, approval), upload.js, rules.js, about.js
  js/views/                      try.js, how.js, trust.js, team.js
  js/charts.js, js/format.js     ported from the old screens (they only draw and format the engine's values; no arithmetic on money)
  vendor/                        three.js, supabase-js (pinned, MIT)
  fonts/                         Playfair Display, Inter (OFL)
  img/cards/, img/loop/          our screenshots
  snapshot/                      booth-mode data: engine exports for the 8 demo borrowers and the 8 stored runs
  files/                         slides PDF, one-pager PDF
  vercel.json                    tells Vercel it is a plain static site (no build step)
  LICENSES.txt
src/loanpilot/screens/           the OLD site, untouched, served at /classic
```

**Two rules carried over from the old screens:**
- The page does **no arithmetic on money**: every figure is the engine's text.
- **Values only a person can give** are asked for in forms, never filled in by the page (ADR 0001).

---

## 7. Working agreements for the build

- **Nothing is committed or pushed.** The changes are made in this checkout. At the end you get the list of every file changed or added, so you can commit and deploy them yourselves.
- **The checks before each hand-over:**
  - the full test suite;
  - a **contract test** that reads the new site's JavaScript, lists every `/api` path it calls, and fails if any is missing from the backend or differs from the old screens;
  - the browser checks, rebuilt for the new site so they press every button in section 4;
  - the 8 demo cases driven through the new screens and compared with their stored records;
  - booth mode with the server stopped;
  - a page on a different origin (as Vercel will be) calling the backend through CORS;
  - phones from 320 px wide, and landscape.
- **What I cannot test here, and you will:**
  - live Gemini (the code path is the one already in use);
  - Supabase sign-in in your browser (I test the guard and the setup preview);
  - the real Vercel deploy and the Cloudflare tunnel (I test a second origin locally, which is the same mechanism).

---

## 8. Build order

| Step | What | Shown to you |
|---|---|---|
| 1 | Backend changes B1 to B4, with tests; the contract test; snapshot export; card images | |
| 2 | Site shell: splash, router with the old route names, top bar, menu, footer, `api.js` with the connection check and booth mode | |
| 3 | Portfolio sphere, live lightbox, grid | ✔ |
| 4 | Login (Supabase, guard, setup preview) and the intro | ✔ |
| 5 | Old screens 1 to 3 (portfolio, loan, events) in the new style | |
| 6 | Case pages 4 to 8 with the live trace, hand-over and approval | ✔ |
| 7 | Upload (screen 9) and Rules (screen 10), About | |
| 8 | Try it, How it works, Trust, Team | |
| 9 | Every-button browser check, demo cases through the new UI, booth mode, CORS, phones, Impeccable | ✔ |
| 10 | Hand-over: the file list, the Vercel and Supabase setup steps, the tunnel steps for Expo day, **the QR reminder** | ✔ |
