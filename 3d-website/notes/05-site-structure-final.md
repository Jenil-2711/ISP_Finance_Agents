# LoanPilot 3D website: the complete structure (final, for the build)

Written 20 Dec 2026, from a full reading of the old prototype's screens (`src/loanpilot/screens/`: `shell.js`, `app.js`, `cases.js`, `case-logic.js`, `confirm.html`) and the approved reference (`3d-website/recreation/index.html`). **It replaces 03 and 04 as the plan to build from.**

**The rule (the owner's words):**
- Learn the structure of the whole old prototype, then implement that same structure with a better look, in 3D.
- Everything connected and working; nothing missed.
- How the parts are deployed and hosted (Vercel, Supabase, servers) is decided after the website is done. Here it appears only as two connection points (section 7).

---

## 0. Principles

1. **Same app, new face.** The new website does everything the old prototype does:
   - the same screens, flows and buttons;
   - the same API calls, with the same paths, request bodies and responses;
   - the same route names in the address bar.
2. **Every number is the engine's.** The page never does arithmetic on money; it formats the engine's text (₹, Indian grouping, dates), as the old `format.js` does. The only numbers the page computes are layout (bar widths, chart positions) and elapsed seconds.
3. **Only a person decides.** Approve, Change and Reject exist only as the person's buttons. Values only a person can give (the expected return, a lender's fee, an amount) are asked for in forms, never filled in (ADR 0001).
4. **Escape everything.** Every text from the server goes in as text, never as markup (as the old `Fmt.esc`).
5. **Premium, not AI slop (guideline 1).**
   - One subject per screen, large type, quiet details.
   - Motion only where it carries meaning.
   - No emoji: the old ⚠ and 📰 become typographic marks.
   - No stock icons.
6. **Never a dead end.** Every screen has a loading state, an empty state, an error state with "Try again", and a way back.

---

## 1. Site map

```
                                 ┌────────────┐
  open the site ───────────────► │  Splash    │ real loading bar
                                 └─────┬──────┘
                                       ▼
                                 ┌────────────┐  not signed in
                                 │  #/login   │◄──────────── any route
                                 └─────┬──────┘
                          sign in / sign up
                                       ▼
                                 ┌────────────┐
                                 │  Intro 3D  │ ~5 s · Skip · off under reduced motion
                                 └─────┬──────┘
                                       ▼
 ┌──────────────────────────── #/  PORTFOLIO SPHERE (home) ───────────────────────────────┐
 │ drag · scroll dolly · grid · card → lightbox: borrower portfolio                       │
 └───┬────────────┬─────────────┬───────────────┬──────────────┬───────────────┬──────────┘
     ▼            ▼             ▼               ▼              ▼               ▼
 #/portfolio/B  #/events/B   #/upload        #/try          #/how          #/trust · #/team · #/about
     │            │  start a case ──────────► #/trace/C ─┬─ #/scenarios/C
     ▼            │                                      ├─ #/refinance/C
 #/loan/L ──► #/rules/L                                  ├─ #/explanation/C
                                                         └─ #/approval/C
```

### Route table

The old routes keep their exact names. The new ones are additions.

| Route | Screen | Was in the old site | Needs sign-in |
|---|---|---|---|
| `#/login` | Login | new | no |
| `#/` | Portfolio sphere (home) | old home was a grid of 8 demo cards: **the sphere replaces it** | yes |
| `#/portfolio/<B>` | Borrower portfolio (screen 1) | same | yes |
| `#/loan/<L>` | Loan detail (screen 2) | same | yes |
| `#/rules/<L>` | Rules panel (screen 10) | same | yes |
| `#/events/<B>` | Event simulator (screen 3) | same | yes |
| `#/trace/<C>` | Live agent trace (screens 4 and 11) | same | yes |
| `#/scenarios/<C>` | Scenario comparison (screen 5) | same | yes |
| `#/refinance/<C>` | Refinance view (screen 6) | same | yes |
| `#/explanation/<C>` | Explanation panel (screen 7) | same | yes |
| `#/approval/<C>` | Approval (screen 8) | same | yes |
| `#/upload` | Upload a letter (screen 9) | was the separate page `/upload`: now a route; the old `/upload` address must still open it | yes |
| `#/about` | Disclaimer and privacy (screen 12) | same | no (linked from the login footer) |
| `#/try` | Try it: guided demo cases | new (guideline 4) | yes |
| `#/how` | How it works | new (guideline 3) | no (an attendee can learn without an account) |
| `#/trust` | Trust | new (guideline 5) | no |
| `#/team` | Team and resources | new (guideline 6) | no |
| anything else | "Not found", with links home | new | n/a |

**Routing rules, kept from the old `route()`:**
- A route that needs an id but has none goes home.
- A 404 on a case forgets the stored case.
- A 404 on a borrower forgets the stored borrower, so "back to the start" never loops.
- Each route change cancels the previous screen's live work: its stream, timers and resize handlers.

---

## 2. Global layers (every screen)

Bottom to top. The reference's order is kept, with the new layers slotted in.

| z | Layer | What it is | From |
|---|---|---|---|
| 10 | **Stage** | The 3D world: the sphere on home; on other screens a dim, slowly drifting field of points stays behind the content, for continuity | reference |
| 12 | **Vignette** | Radial darkening; fades out on content screens and in the lightbox | reference |
| 20 | **Content** | The screen's own content (`<main>`), scrolling normally on every screen except home | new |
| 54 | **Scroll cue** | "Drag to rotate" on home only | reference |
| 55 | **Corner cards** | Home: the product card (bottom left) and the colophon (bottom right) | reference |
| 56 | **Grid toggle** | Home only, after the scroll dolly | reference |
| 58 | **Approval bar** | Fixed at the bottom of every case screen while a proposal waits: "Waiting for your decision. Recommended: … · Review and decide →" | old |
| 60 | **Header** | Wordmark, quick nav, borrower picker, menu button (section 2.1) | reference + old |
| 70 | **Toasts** | Short confirmations ("Saved. Press Resume to carry on.") and connection notices | new |
| 80 | **Menu** | Full-screen menu (section 2.2) | reference |
| 90 | **Lightbox** | Home only: a borrower's portfolio (section 4.2) | reference |
| 200 | **Intro** | The 3D intro after sign-in | reference (film → code) |
| 250 | **Splash** | Loading | reference |
| 300 | **Cursor** | Dot, fine pointers only | reference |

### 2.1 Header (fixed top)

| Part | Behaviour | From |
|---|---|---|
| Wordmark **Loan*Pilot*** | Goes to `#/`. `mix-blend-mode: difference` over the sphere; plain over content screens | reference |
| **Quick nav**: Portfolio · Loan · Rules · Events · Trace · Upload | Same logic as the old `navItems()`:<br>• Portfolio → `#/portfolio/<B>`, or `#/` if no borrower<br>• Loan and Rules need a stored loan; Events needs a stored borrower; Trace needs the last case<br>• items not available yet are shown greyed, with `aria-disabled`<br>• the current one is marked<br>Desktop only (over 900 px); on smaller screens these items move into the menu | old `shell.js` |
| **Borrower picker** | • A list "Pick a demo borrower…" (each row "B0005 · DC05 · Tenure stretched after a rate hike")<br>• A box "or type B0123" with **Go**<br>• Error under it: "A borrower id looks like B0005."<br>• Opens `#/portfolio/<B>`<br>Desktop: in the header. Phone: in the menu | old `shell.js` |
| **Menu** button | The reference's two-bar icon, turning into an X | reference |
| Signed-in name | "Jenil" (or the email) beside the menu button; opens the menu | new |

**Kept in browser storage, under the same keys as the old site** (so both sites agree): `lp.borrower`, `lp.loan`, `lp.case`. If storage is blocked, the site still works.

### 2.2 Menu (full screen, clip-path wipe)
- **Giant serif links:**
  - Portfolio
  - Events
  - Upload a letter
  - Try it
  - How it works
  - Trust
  - Team
- **Small links:** About (disclaimer and privacy) · Sign out.
- **On phones it also holds:**
  - the quick nav (Loan · Rules · Trace, each greyed when not available);
  - the borrower picker.
- **Corner block:**
  - "Team LoanPilot · Ahmedabad University";
  - jenilchardva11@gmail.com · jay.p.11@ahduni.edu.in.
- **Escape** closes it.

### 2.3 Footer (every content screen) and colophon (home)
The same facts as the old footer, in the new type:
- "Educational project, not financial advice. All data is made up. Names, addresses and numbers are hidden before any AI reads anything."
- **Mode** (from `/api/health`):
  - "Live AI: Gemini …" or "Demo mode: …";
  - the fallback line if the live AI is unavailable;
  - "AI requests today: N of 500" when given;
  - "Rates and balances are as of 11 Dec 2026".
- **News engine** (from `/api/news/status`): running / partly paused / paused, then "The news is real; the loans and rates it is applied to are made up."
- **Links:** Disclaimer and privacy (`#/about`).

The colophon on home is shortened to "Synthetic data · Not financial advice · Demo mode/Live AI".

### 2.4 Shared states (every screen)

| State | Look | Text (old wording kept) |
|---|---|---|
| Loading | A thin progress line under the header, and a quiet "Loading borrower B0005…" | "Loading …" |
| Error | A glass panel with a red edge | "**That did not work.** <server's message> Nothing was changed. **Try again** · Back to the start" |
| Empty | A glass panel | per screen (sections 4.x) |
| No connection to the server | A full-width quiet bar under the header, with **Retry** | "Can't reach the LoanPilot server. Nothing was changed." |
| Not found | A centred serif line, with a link | "There is nothing here. Back to the portfolio" |

### 2.5 Shared components (the design system, extended from the reference)

| Component | Use | Old equivalent |
|---|---|---|
| **Figure card** (label, big value, note) | Income, EMI burden, rate, months left … | `.card .k .v .n` |
| **Badge** (ok / warn / bad / neutral) | Affordability, case state, rule status | `.badge` |
| **Chip** | Employment, credit score, lender, "Teaser offer", "recommended" | `.chip` |
| **Notice** (info / warn / bad / ok) | Warnings, hand-over, estimate note | `.notice` |
| **Glass panel** | Each section of a screen | `.panel` |
| **Table** (numbers right-aligned, scrolls sideways on phones) | Loans, options, costs, rankings | `.table-wrap table` |
| **Engine figure** (underlined, "✓ engine" tag, tooltip with its source) | Every figure in an explanation | `.fig` |
| **Buttons:** primary, secondary, danger, link | All actions; 44 px targets, visible focus ring | `.go`, `.go.sec`, `.danger`, `.link` |
| **Form row** (label above input, error line under it) | Every form | `.row`, `.err` |
| **Charts** (SVG, drawn at the box's real width, redrawn on resize) | balance, interest against principal, EMI against tenure, horizontal bars, break-even | old `charts.js`, restyled for the dark theme |
| **Step card** (number, agent, state, duration, AI calls, tools) | The live trace | `.stepcard` |

**Tokens** (from the reference):
- black ground `#000`, ink `#f4f2ef`, dim `#8c8783`, lines `rgba(244,242,239,.28)`;
- **one accent** for "engine-verified" and primary actions: a cool green `#7fd4a8` (it checks at 4.5:1 or better on black);
- warn `#e7b765`, bad `#ef8a80`, used only for states.
- Fonts: Playfair Display (titles, big figures) and Inter (everything else), **self-hosted**.

---

## 3. Splash, login and intro

### 3.1 Splash
- `Loan<em>Pilot</em>`, a 1 px progress bar and the tag "Reimagining Finance · 2026".
- **The bar counts:**
  - the fonts;
  - the 21 card images;
  - the first `/api/health` and `/api/borrowers?demo_only=true` answers (or their failure);
  - the 3D scripts.
- It holds at least 1.15 s and at most 9 s, as the reference does.

### 3.2 Login (`#/login`)
Layout, desktop (two halves), top to bottom:

| Left: advertise (guideline 2) | Right: the form |
|---|---|
| Wordmark | Tabs: **Sign in** · **Create account** |
| The pitch in one sentence (from 03, section 4.1) | Name (Create account only, optional) |
| A 6-second loop of real screens (trace → verdict → explanation → approval), "Real screens, synthetic data" | Email · Password (show/hide) |
| "Team LoanPilot · Jenil Charadva and Jay Patel · Ahmedabad University" | **Sign in** / **Create account** button |
| **Try it**: switches to the Create account tab and focuses it | "Forgot password?" sends a reset email |
| Links: How it works · Trust · Team (open without signing in) | "Use any email. Never enter real loan or account details on this site." |

- **Background:** the dim drifting point field (three.js).
- **Phone:** the form first, then the pitch.
- **States:**
  - signing in…;
  - a wrong password, in plain words;
  - "Check your inbox to confirm your email" (if confirmation is on);
  - while the login is not set up yet: "Login is not set up yet" and **Preview without login (setup only)**, which disappears once the keys are set.
- **After success:** the intro, then `#/`. Or the route the visitor first asked for, if it needed sign-in.

### 3.3 Intro (after sign-in, ~5 s)
1. 1,000 points drift.
2. They gather into a ring.
3. The ring tilts to the sphere's angle.
4. A black veil.
5. The sphere, already laid out, is revealed.

**Skip**, as in the reference. Under reduced motion, or with no WebGL, the intro is skipped.

---

## 4. Every screen, top to bottom

Each screen starts below the header and ends with the footer. "→" means "goes to". API calls are given exactly.

### 4.1 `#/`: Portfolio sphere (home): the reference, with our content
**Data:**
- `/api/borrowers?demo_only=true` (the 8 demo borrowers);
- the 21 card images (our screenshots, section 6).

| Part | Content |
|---|---|
| Sphere | 21 cards on the Fibonacci sphere: the screens of the 8 demo borrowers' cases. **Drag to rotate** (momentum, ±32° pitch), **scroll 16vh to move closer**, depth wash. Exactly the reference's maths, including the headline fix |
| Centre headline | "See the Loan Behind the EMI" (words rise in, as in the reference) |
| Product card (bottom left) | LoanPilot mark · **LoanPilot** · "Five AI agents read your loan, re-plan it when life changes and check whether switching lenders pays. Every number comes from tested code; you decide." Hidden once you scroll in |
| Colophon (bottom right) | "Synthetic data · Not financial advice" plus the mode |
| Cue | "Drag to rotate" |
| Grid toggle | Appears after scrolling in. **Grid view**: the 21 screens, captioned "B0005 · Tenure stretched after a rate hike" |
| **Card click** (or Enter on the card in front) | The lightbox: the borrower's portfolio (4.2) |
| Keyboard | ← → ↑ ↓ rotate the sphere; Tab moves to the cards in front; Enter opens one |

### 4.2 Lightbox: a borrower's portfolio (on home)
It grows from the card (FLIP), as in the reference.

**Data:** `/api/borrowers/<B>`.
- **The screen itself:** the card's screenshot, large.
- **Title:** "Borrower B0005", with chips: DC05 · "Tenure stretched after a rate hike" · Salaried · Credit score 742.
- **Five figures** (all from the response):
  - monthly income;
  - EMI burden (share and EMIs a month);
  - spare money;
  - savings;
  - affordability badge.
- **Loans:** one row each, loan · type, rate type · rate now · EMI · balance · months left.
- **Buttons:**
  - **Open full portfolio** → `#/portfolio/<B>`;
  - **Start a case** → `#/events/<B>`;
  - **Close**.
- **Escape** or a click outside closes it.
- **States:** loading, shown in the plate; and an error with **Try again**.

### 4.3 `#/portfolio/<B>`: Borrower portfolio (old screen 1)
**Data:**
- `/api/borrowers/<B>`;
- `/api/news/notices?borrower_id=<B>`.

Top to bottom:
1. **Title:** "Borrower B0005" with chips: demo case and story, employment, credit score.
2. **Five figure cards:** income (after tax), EMI burden (EMIs a month), spare money (a month, after EMIs and expenses), savings (ready to use), affordability (badge, "the engine's own check").
3. **News banners**, one per notice:
   - the message;
   - chips: Recorded news / Low confidence / Official source / Newspaper only;
   - loan and article title (source name);
   - "The engine says: …" with the engine's figures only;
   - "Sources disagree: …" if so;
   - **Show the source's own sentence** (quote, plus **Open the source** link);
   - **Open the case and decide →** (`#/trace/<C>`);
   - **Dismiss** (`POST /api/news/notices/<id>/dismiss`, then the banner leaves).
4. **Warnings:**
   - EMI burden not ok ("Your EMIs are X% of your income, which the engine marks as stretched");
   - each floating loan whose rate will reset ("LN00005: the rate resets on … and will change from … to …").
5. **Loans table:** Loan (link) · Type, rate type · Rate now · EMI · Balance · Months left (tooltip "As rates stand today, with the EMI unchanged") · **Open →** (`#/loan/<L>`). Empty: "This borrower has no open loans."
6. **Cases table:** Case · What (event, loan) · State badge · **Decide →** (if waiting, `#/approval/<C>`) · **Open →** (`#/trace/<C>`). Empty: "No cases yet."
7. Link **Simulate an event for this borrower →** (`#/events/<B>`).

**3D touch:** the five figure cards tilt slightly toward the pointer (parallax; off under reduced motion).

### 4.4 `#/loan/<L>`: Loan detail (old screen 2)
**Data:**
- `/api/loans/<L>`;
- `/api/loans/<L>/charts`;
- `/api/news/notices?loan_id=<L>`.

1. **← Borrower B…** (back link).
2. **Title:** "LN00005 · Home loan", with chips: rate type, lender type, lender, sanctioned date and amount.
3. **Figure cards:**
   - **Rate story:**
     - floating: "Rate now: benchmark X% + spread Y%, set on …" and "Next reset: … the rate becomes …" (or "stays … while the benchmark holds");
     - fixed: "fixed for the whole loan: it never resets".
   - **EMI;** **balance owed** (EMIs paid); **months left** ("as rates stand today, with the EMI unchanged"); **interest paid so far** (and over the whole loan).
4. **News banners** for this loan (as in 4.3).
5. **Approved plan** notice, if any: "Your approved plan: … (saved …, decision …)".
6. **Three charts:**
   - balance over time;
   - interest against principal;
   - EMI against tenure.
7. **Small print:**
   - the charts' assumption;
   - the rule category;
   - **See the rules for this loan →** (`#/rules/<L>`).
8. **Simulate an event for this borrower →**.

### 4.5 `#/rules/<L>`: Rules panel (old screen 10)
**Data:**
- `/api/rules/<L>`;
- `/api/loans/<L>`.

1. **← Loan L**.
2. **Title:** "Rules for L · Type loan", with chips: rate type, NBFC layer or lender type, lender, sanction.
3. **Intro line,** with the category.
4. **The flag:**
   - "N terms in the contract are not allowed by the rules … flags, not legal findings";
   - or "Nothing in the contract goes against the rules".
5. **Two panels side by side,** each with part-prepayment charge, foreclosure charge and lock-in:
   - **What the rules allow** (and the reason);
   - **What the contract says** ("From the loan's own papers").
6. **The rule that decided this:** rule cards (id, status chip, text).
7. **Contract terms the rules do not allow:** breach cards (term, rule, status, detail), if any.
8. **All the rules, and how sure we are:** every rule card, with "used for this loan" marked; plus the note on "Verified" against "Secondary sources only".
9. **Simulate an event for this borrower →**.

### 4.6 `#/events/<B>`: Event simulator (old screen 3)
**Data:**
- `/api/borrowers/<B>`;
- `/api/benchmark-changes?limit=20`.

1. **← Borrower B**; title "Event simulator".
2. **Lead line:** "Each button starts a case: the agents work on it and stop at your approval. Nothing is decided without you, and nothing here can move money or switch a loan."
3. **No open loans:** a warning, and the Start buttons are disabled.
4. **Six panels:**

| Panel | Controls | On press | API |
|---|---|---|---|
| **A rate change the engine found** (wide) | "For which loan?" list; a table of the real benchmark changes for that loan's benchmark (date, benchmark, old → new, loans reached) with **Analyse this change** per row; "fixed rate" and "no change" messages | Starts the case, then `#/trace/<C>` | `POST /api/events` `{event_type:"rate_change", borrower_id, loan_id, detail:{effective_date}}` |
| **Income changed** | "New monthly income (₹)" · **Start** | as above | `{event_type:"income_change", borrower_id, detail:{new_monthly_income}}` |
| **A bonus: prepay or invest?** | Loan · Bonus amount (₹) · Expected return (% a year) · Return is before or after tax · **Start**. Refuses with no return: "Please give the return you expect. It is never assumed." | Saves the return, then starts the case | `POST /api/facts/investment-return` `{borrower_id, annual_return_pct, return_basis}`, then `{event_type:"bonus", borrower_id, loan_id, detail:{amount}}` |
| **Should I switch lenders?** | Loan · **Check offers for this loan** | as above | `{event_type:"new_offer", borrower_id, loan_id, detail:{}}` |
| **Which loan should I pay down first?** | Amount (₹) · **Start** (disabled with fewer than two loans: "This needs at least two loans to compare.") | as above | `{event_type:"borrower_question", borrower_id, detail:{topic:"loan_order", amount}}` |
| **Upload a sanction letter** | **Open the upload screen →** | `#/upload` | n/a |

Each panel has its own error line, showing the server's message. A started case is remembered as `lp.case`.

5. **Your cases:** the cases table (as in 4.3), then "Starting a case opens its live trace. A case waits for your decision before anything is saved."

**3D touch:** the rate-change table shows the benchmark moves as a small depth timeline (dots on a line in perspective); the row buttons stay the main control.

### 4.7 The case screens (old screens 4 to 8): shared parts
**Data for all:** `/api/cases/<C>`. The case is remembered as `lp.case`, along with its borrower and loan.

- **Case header** (every case screen):
  - "Case C · event type";
  - title: the event in words (old `eventLabel`), e.g. "Rate change of 4 Dec 2026 on LN00005";
  - **state badge** (Starting / The agents are working / Waiting for your approval / Approved / Changed by you / Rejected / Stopped: needs you / Failed);
  - chips: **Borrower B** (link) · **Loan L** (link) · **Rules for L** (link) · the **AI chip**: "Demo mode", "Demo mode (Gemini unavailable)" with a tooltip on why, or "Live AI: Gemini" / "Live AI: Claude".
- **Case sub-nav:** Trace · Scenarios · Refinance · Explanation · Approval.
  - Each one is greyed when the case has nothing for it (old `caseNav`).
  - A greyed one explains why on hover: "No scenarios were priced for this case."
- **Hand-over notice** (every case screen except Trace, when the case stopped): "This case stopped and needs you. <last note> **See why and what to do →**" (`#/trace/<C>`).
- **Approval bar** (fixed bottom, on every case screen except Approval, while waiting): "Waiting for your decision. Recommended: … · **Review and decide →**".

### 4.8 `#/trace/<C>`: Live agent trace (old screens 4 and 11)
**Data:**
- `/api/cases/<C>`;
- **the live stream** `/api/cases/<C>/stream?after=<last seq>`. It is a server-sent event stream with these kinds: `case_state`, `step`, `model_call`, `tool_call`, `tool_result`, `tool_error`, `blocked`, `answer`, `number_check`, `cost`, `end`.

Top to bottom:
1. **Live line:** "Live: the agents are working" / "Reconnecting to the live trace…" / "Finished".
2. **Hand-over panel** (when stopped). "I stopped and need you to take over", with:
   - the reason;
   - the checkpoint line;
   - **one form per need:**
     - **Your expected return:** % a year, before or after tax, **Save** (`POST /api/facts/investment-return`);
     - **The lender's fee:** ₹, **Save** (`POST /api/facts/conversion-fee` `{loan_id, fee}`);
     - **A detail is missing:** "Start a new case from the Events screen →";
     - **anything else:** shown as text;
   - after a Save: "Saved. Press Resume to carry on.";
   - **Resume with this** (if a form can fix it) or **Try again** (`POST /api/cases/<C>/resume`, then the stream re-opens), with its explanation line and error line;
   - if the engine's figures were kept: "The explanation could not be written, so the engine's own figures are on the Explanation page".
3. **Cost box:**
   - this run and today, each against its cap, with a meter;
   - AI requests today, if given;
   - in demo mode: "not real spending".
4. **What happened:** the list of state changes, with badges, who, and the note.
5. **The runs:** "First run", "Run 2, after you resumed the case". Each run is a list of **step cards**:
   - number, agent name, done / working… / stopped, duration, AI calls;
   - **Blocked** lines ("text aimed at the AI was found … and removed before the AI saw it");
   - **tools:** name, answered / refused / running, +seconds, arguments, refusal text, and **Show / Hide the engine's result** (the engine's raw result, "Shortened for the page: N more characters").
6. **The number check card:** "every figure matches the engine" or "did not pass", with the problems.

**Behaviour, kept from the old screen:**
- reconnects by itself and resumes from the last event;
- repaints at most once a frame;
- a finished case replays its trace and ends at once;
- leaving the screen closes the stream.

**3D touch:** each new step card arrives from depth (it slides forward in Z and settles), and a thin line of light runs down the left edge through the agents as they work. Off under reduced motion.

### 4.9 `#/scenarios/<C>`: Scenario comparison (old screen 5)
1. **Lead line:** "Every figure below is the calculation engine's, priced by the Scenario agent. The page only lays them side by side."
2. **The options you can choose:** a table (scenario, recommended chip, loan, EMI, months left, interest to pay, charges now, affordability badge and note); two bar charts (interest to pay, months left) when there are more than one.
3. **What if things change:**
   - the base case first, then each change measured against it;
   - a table with the change in interest and the change in months;
   - two bar charts.
4. **Prepay or invest: side by side** (each comparison):
   - "The expected return is X% a year, before or after tax. That is the figure you gave …";
   - **If you prepay:** charge, interest saved, months saved, value at the end;
   - **If you invest:** time to grow, value at the end;
   - a bar chart of the two end values;
   - "The page does not pick one for you: you decide."
5. **Warnings;** **Not priced** (with reasons); **What this assumes**.
- **Empty:** "No scenarios were priced for this case. The Scenario agent runs for a rate change, an income change or a bonus …", plus **Back to the trace**.

### 4.10 `#/refinance/<C>`: Refinance view (old screen 6)
One verdict panel per loan:
1. "The answer for L", then the **verdict** set very large (Switch / Stay / Negotiate / Wait), then **"An estimate: confirm with your bank before you act."** directly under it.
2. Chips: Teaser offer (if so), Offer id, rate.
3. **Reasons** (list); lock-in end; the teaser note; "This answer is not complete yet" with what is needed.
4. **Two columns:**
   - **What switching costs:** processing fee, other charges, foreclosure charge, GST, total;
   - **What you get back:** EMI now, EMI after switching, saved in the first month, break-even "month N of M", saved by the end.
5. **Margin check:** passed or not passed, and why.
6. **The saving against the cost:** the break-even chart (`/api/loans/<L>/charts/refinance/<offer>`), "Loading the curve…", or "The curve could not be loaded: …".
7. "No offer passes the break-even check …" when there is no offer.
8. The estimate notice.
- **Empty:** "This case has no switch-or-stay answer …".

**3D touch:** the verdict word stands in front of the panel in slight perspective, the panel's one hero moment.

### 4.11 `#/explanation/<C>`: Explanation panel (old screen 7)
1. **In plain words:**
   - "Each figure is marked ✓ engine because it comes straight from the calculation engine. The AI chose the words around them, never the numbers.";
   - the paragraphs (title tag, then text with **engine figures** and terms).
2. **Worth knowing** (notes) · **What this assumes**.
3. **Why this is recommended:**
   - the goal note;
   - per decision: recommended, the **loan ranking table** (#, loan, rules link, flag, return a year, charge, interest saved, money that goes in, and the ranking note), reasons, "What would change it", "Close in total cost";
   - **Rule flags for you**.
4. The estimate notice.
5. **How these numbers were checked:**
   - the try count;
   - **All N figures and where each came from** (expandable table).
- **Fallback:** "The explanation could not be written. It did not pass the number check, so nothing the AI wrote is shown. These are the calculation engine's own figures." Then the figure tables.
- **Empty:** "There is no explanation yet …" (still working, or stopped before).

### 4.12 `#/approval/<C>`: Approval (old screen 8)
1. **The recommendation** (or "What was recommended"): the option card (figures per decision, "recommended"), the estimate, **Read the explanation →**.
2. **The other options:** option cards.
3. **Your decision** (while waiting):
   - "Only you can decide. Nothing happens to your loans: the decision is recorded, and an approved plan is saved as your baseline.";
   - a "why not" notice when approval isn't allowed;
   - the buttons:

| Button | Confirm step | Request |
|---|---|---|
| **Approve** | "Approve: <recommended>. This records your approval and saves the plan as your baseline. It does not move money or switch anything." **Confirm approval** · **Go back** | `POST /api/cases/<C>/decision` `{outcome:"approve"}` |
| **Change…** (disabled if approval isn't allowed; titled when there is no other option) | "Which option?" list (the others, plus "None of these: I will describe my own plan"); "Your own plan, or your reason" (needed for your own plan). **Confirm my choice** · **Go back** | `{outcome:"change", chosen, reason}` |
| **Reject…** | "Why? (needed)". **Confirm rejection** · **Go back** | `{outcome:"reject", reason}` |

   Under every confirm: "Please don't write names, addresses or phone or account numbers in your words: they are refused." Errors are shown in place, including the server's personal-data refusal.
4. **After deciding:** the record panel:
   - "You approved this proposal" / "You chose a different plan" / "You rejected this proposal";
   - your choice, recommended, your reason, decision record id, saved as your plan;
   - **See it on loan L →**;
   - "Only your decision was recorded. LoanPilot never moves money, applies for, signs or switches a loan."
- **Empty:** "There is nothing to decide …".

**3D touch:** on confirm, the chosen option card lifts forward and settles into the record panel (FLIP, as the lightbox).

### 4.13 `#/upload`: Upload a letter (old screen 9)
**Data:**
- `/api/samples`;
- `/api/demos`;
- `POST /api/read-sample/<n>`;
- `POST /api/read` (a PDF or one photo);
- `POST /api/read-pages` (2 to 5 photos);
- `POST /api/demo/<kind>`;
- `POST /api/<session>/edit`, `/check`, `/carry-on`, `/confirm`, `/cancel`.

1. **The start bar:**
   - **A sample letter** (a list of the 60, "SL0001 …") · **Read this sample letter**;
   - **Your own file**: a PDF, or up to 5 photos of the letter's pages in order (JPG or PNG);
   - **A hard case** (a list of the 7 demos: missing charge, unclear lock-in, two loans, **hidden instruction**, not a loan, scanned photo, rough phone photo) · **Go**;
   - the mode line: "demo reader (scripted, not the live AI)" or "live AI".
2. **Reading banner:** "Reading your letter…" (and "N pages" for photos).
3. **Hand-over banner** (when the reader stops): "I stopped and need you to take over", the reason, and what to do.
4. **Check what was read.** Two columns:
   - **left:** the letter's text as paper;
   - **right:** the 16 fields.
   
   The banners:
   - "Read from a scan" (and "N pages"): "check every value";
   - settled / done / problem.

   Each field shows its state and its actions:

| Field state | Shows | Actions |
|---|---|---|
| found | the value, the **proof sentence** from the letter (highlighted on the paper) | **Edit** |
| uncertain | the value, why it's uncertain | **I checked it** (`/check`) · **Edit** |
| missing | "type it from your paper" input | **Save** (`/edit`) |
| entered by you | your value, "entered by you" | **Edit** |
| check failed | the problem | **Edit** |

5. **Actions:**
   - **Confirm these details** (disabled until everything is settled; `/confirm`), then "Confirmed.";
   - **Cancel: don't use this loan** (`/cancel`);
   - **Continue anyway?** (only while not confirmable; `/carry-on`), then "I can't continue." with the explanation.
6. A small note on the Document Reader: what it does, and that a letter is read in a temporary folder.

The old `/upload` address must open this route.

### 4.14 `#/try`: Try it (new, guideline 4)
1. **A banner that stays on screen:** "Synthetic data only. These borrowers are made up. Never enter real account or loan details."
2. **8 case cards:** the demo case, the story and one key engine figure from the stored record, e.g. "171 months left, not 162".
3. **On a card:**
   - **Run it live:** sends exactly the event in `demo-cases/cases.json`. For the bonus case, it first saves the person's return through `/api/facts/investment-return`, with the figure shown as "the person's own: 7% a year after tax". Then it opens `#/trace/<C>`, where the real agents work.
   - **See the recorded run:** opens the stored run in a read-only replay, with the same step-by-step look as the trace (input → steps → output), labelled "Recorded run".
4. **Read a letter:** links to `#/upload` with the hidden-instruction demo pre-selected.
5. **A line:** "Every figure comes from the calculation engine. The agents stop at your approval; nothing moves money."

### 4.15 `#/how`: How it works (new, guideline 3)
As designed in 03, section 4.3:
1. The finance task in plain words.
2. **The sticky 3D agent ring:** Document Reader, Refinance Monitor, Scenario, Planner, Explainer, then the number check gate, then **You**. A line of light carries a case along as you scroll.
3. The routes per event (step diagram).
4. Tools and data. The counts come from the server when connected, otherwise from the stored numbers.
5. "Where a person must approve".
6. **"The AI reasons. Code enforces. You decide."**

### 4.16 `#/trust`: Trust (new, guideline 5)
As 03, section 4.5:
- tests;
- accuracy;
- speed;
- cost (with today's live figures from `/api/health`);
- what it gets wrong;
- controls and limits;
- the disclaimer;
- the 1,483-point field coloured by the batch verdicts.

### 4.17 `#/team`: Team and resources (new, guideline 6)
- **People:** Jenil Charadva and Jay Patel, with monograms and GitHub links.
- **Course:** Reimagining Finance with Agentic AI, Ahmedabad University, Prof. Arun Gupta. **Expo 24 Dec 2026.**
- **Resources:** repository · slides (PDF) · one-pager (PDF).
- **Contact:** both emails, as text and mail links.
- **QR space:** "Scan for this site" (the team adds the code).

### 4.18 `#/about`: Disclaimer and privacy (old screen 12)
**Data:** `/api/health`.

The old screen's five panels, in the new type:
1. **Educational project, not financial advice** (warning).
2. **What LoanPilot does, and does not do.**
3. **Where the numbers come from.**
4. **The data** (dataset version, as-of date).
5. **Privacy:** what is hidden, the lookup table, the mode line, where things are saved.

**One correction:** the old text says live mode sends text to "the Claude API". The new text names the provider `/api/health` reports (Gemini or Claude).

---

## 5. The data contract (everything the front end calls)

All calls go through one module, `api.js`, with the old `api()` behaviour:
- JSON in and out;
- an error message taken from the server's `detail` (string or list);
- the HTTP status kept on the error.

The server address comes from `config.js` (section 7).

| # | Method · path | Used on | Request | Response fields the site uses |
|---|---|---|---|---|
| 1 | GET `/api/health` | splash, footer, cost box, about, trust | n/a | mode, mode_note, fallback, provider, model, requests_today, requests_per_day, cost_today, cap_per_run, cap_per_day, dataset_version, as_of, cases |
| 2 | GET `/api/borrowers?demo_only=true` | splash, picker, sphere | n/a | borrowers[]: borrower_id, demo_case_id, employment_type, open_loans |
| 3 | GET `/api/borrowers/{B}` | lightbox, portfolio, events | n/a | borrower (overview, affordability), loans[] (status, rate_story), cases[] |
| 4 | GET `/api/loans/{L}` | loan, rules | n/a | loan, rate_story, baseline |
| 5 | GET `/api/loans/{L}/charts` | loan | n/a | balance, interest_principal, emi_vs_tenure, emis_paid, total_interest, assumption |
| 6 | GET `/api/loans/{L}/charts/refinance/{offer}` | refinance | n/a | series, switching_cost, break_even_month |
| 7 | GET `/api/benchmark-changes?limit=20` | events | n/a | changes[] |
| 8 | GET `/api/rules/{L}` | rules | n/a | allowed, contract, breaches, rules, category, nbfc_layer, lender_type, lender_id |
| 9 | POST `/api/events` | events, try | event_type, borrower_id, loan_id?, detail | case_id, state, stream |
| 10 | GET `/api/cases/{C}` | every case screen | n/a | case, extra, mode, running |
| 11 | GET `/api/cases/{C}/stream?after=n` (SSE) | trace | n/a | the event kinds listed in 4.8 |
| 12 | POST `/api/cases/{C}/decision` | approval | outcome, chosen?, reason | case, extra |
| 13 | POST `/api/cases/{C}/resume` | trace | {} | case_id, state, stream |
| 14 | POST `/api/facts/conversion-fee` | trace | loan_id, fee | saved |
| 15 | POST `/api/facts/investment-return` | events, trace, try | borrower_id, annual_return_pct, return_basis | saved |
| 16 | GET `/api/news/status` | footer | n/a | state, message |
| 17 | GET `/api/news/notices?borrower_id=` / `?loan_id=` | portfolio, loan | n/a | notices[] |
| 18 | POST `/api/news/notices/{id}/dismiss` | portfolio, loan | n/a | n/a |
| 19 | GET `/api/samples` | upload | n/a | the 60 sample letters |
| 20 | GET `/api/demos` | upload | n/a | the 7 hard cases |
| 21 | POST `/api/read-sample/{n}` | upload | n/a | session, fields, letter, mode, scanned, can_confirm, handover |
| 22 | POST `/api/read` | upload | a PDF or photo (multipart) | as 21 |
| 23 | POST `/api/read-pages` | upload | 2 to 5 photos (multipart) | as 21 |
| 24 | POST `/api/demo/{kind}` | upload | n/a | as 21 |
| 25 | POST `/api/{session}/edit` | upload | key, value | as 21 |
| 26 | POST `/api/{session}/check` | upload | key | as 21 |
| 27 | POST `/api/{session}/carry-on` | upload | n/a | explanation |
| 28 | POST `/api/{session}/confirm` | upload | n/a | confirmed record |
| 29 | POST `/api/{session}/cancel` | upload | n/a | cancelled |

That is **29 calls**: the 28 the old site makes plus the stream.

**Before building each screen, its calls are checked against the old code and the backend,** field by field, to the exact request and response shapes. (This table names the fields the screens read. The build copies the exact bodies from the old code.)

---

## 6. Assets
- **21 card images:** our screenshots from `demo-cases/DC0*/screens/` (allocation in 03, section 6). Cropped to 3:2, WebP, at two sizes; one portrait card.
- **Login loop:** 5 frames from the same screenshots.
- **Fonts:** Playfair Display and Inter WOFF2 (Open Font Licence).
- **Libraries:** three.js and supabase-js, pinned files shipped with the site (MIT), listed in `LICENSES.txt`.
- **Files:** the slides PDF and the one-pager PDF from `presentation/`.

---

## 7. Connection points (decided after the website is built)

The website keeps **two** settings in `js/config.js` and nothing else:

| Setting | Meaning | Default |
|---|---|---|
| `SERVER` | Where the API is. Blank means "the same address as this page", exactly like the old site | blank |
| `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY` | The login. While these are placeholders, the setup preview shows | placeholders |

**Login, the simplest form:** Supabase email and password, through one module (`auth.js`: sign up, sign in, sign out, reset, current user, guard). How Vercel, Supabase and the API are joined is decided later, without changing any screen.

---

## 8. Files

```
3d-website/site/            (built here first; where it lives in the repo is decided at the connection step)
  index.html                the layers of section 2, and one <main> for the screens
  css/site.css              tokens, components (2.5), screens, breakpoints, reduced motion
  js/config.js              section 7
  js/api.js                 section 5: every call, the stream helper, errors
  js/auth.js                login and guard
  js/router.js              the route table (section 1), cancellation of live work per route
  js/shell.js               header, quick nav, picker, menu, footer, toasts; lp.borrower / lp.loan / lp.case
  js/format.js              ported from the old site unchanged (₹, Indian grouping, dates, escaping)
  js/charts.js              ported from the old site, restyled for the dark theme
  js/case-logic.js          ported from the old site unchanged (states, caseNav, groupTrace, needForms, decisionState, splitScenarios, figureRows, signed)
  js/three/                 intro.js, points.js (login, stage, trust), ring.js (how it works)
  js/sphere.js              the reference's sphere, grid, lightbox, keyboard
  js/screens/               portfolio.js, loan.js, rules.js, events.js, trace.js, scenarios.js, refinance.js, explanation.js, approval.js, upload.js, about.js
  js/views/                 login.js, try.js, how.js, trust.js, team.js
  vendor/, fonts/, img/, files/, LICENSES.txt
```

**Ported as-is, so the behaviour stays identical:** `format.js` and `case-logic.js` (already tested in `tests/backend/test_case_logic.py`), and the charts' maths. Only the look changes.

---

## 9. "Nothing missed": the checklist

Every row is a requirement. It is ticked only when a browser check presses or reads it on the new site and sees the right result.

**Shell**
- S1 wordmark → home
- S2 quick nav, six items, with greying rules
- S3 picker list
- S4 picker typed id + Go
- S5 picker error text
- S6 menu open and close, Escape
- S7 menu links (9)
- S8 Sign out
- S9 footer mode line
- S10 footer news line
- S11 footer About link
- S12 `lp.*` keys kept

**Login**
- L1 Sign in
- L2 Create account (with name)
- L3 Forgot password
- L4 show/hide password
- L5 Try it focuses Create account
- L6 errors in plain words
- L7 setup preview while unset
- L8 guard on every protected route
- L9 return to the asked route after sign-in

**Home**
- H1 sphere of 21
- H2 drag with momentum
- H3 scroll dolly
- H4 grid toggle and grid
- H5 lightbox from sphere and grid
- H6 lightbox portfolio data
- H7 Open full portfolio
- H8 Start a case
- H9 keyboard rotate and open
- H10 headline centred
- H11 intro → reveal, Skip

**Portfolio (4.3)**
- P1 five figure cards
- P2 news banner with chips
- P3 Show the source's own sentence
- P4 Open the source
- P5 Open the case and decide →
- P6 Dismiss
- P7 affordability warning
- P8 reset warnings
- P9 loans table with Open →
- P10 cases table with Decide → and Open →
- P11 Simulate an event →
- P12 empty loans and empty cases

**Loan (4.4)**
- N1 back link
- N2 chips
- N3 rate story, floating and fixed
- N4 four figure cards
- N5 news banners
- N6 approved-plan notice
- N7 three charts, redrawn on resize
- N8 rules link
- N9 events link

**Rules (4.5)**
- R1 back link
- R2 flag, both kinds
- R3 allowed against contract
- R4 deciding rule
- R5 breaches
- R6 all rules with "used"
- R7 events link

**Events (4.6)**
- E1 no-loans warning and disabled buttons
- E2 loan list for rate changes
- E3 benchmark table with fixed and no-change messages
- E4 Analyse this change
- E5 income Start
- E6 bonus refuses without a return
- E7 bonus saves the return, then starts
- E8 Check offers for this loan
- E9 which-loan-first, disabled under two loans
- E10 which-loan-first Start
- E11 upload link
- E12 per-panel error lines
- E13 your cases

**Case shared (4.7)**
- C1 header and state badge
- C2 borrower, loan and rules chips
- C3 AI chip, three kinds
- C4 sub-nav greying with reasons
- C5 hand-over notice
- C6 approval bar and Review and decide →

**Trace (4.8)**
- T1 live line, three texts
- T2 cost box and meters
- T3 AI requests line
- T4 demo spending note
- T5 what happened
- T6 step cards
- T7 blocked lines
- T8 tool rows
- T9 Show/Hide the engine's result
- T10 shortened note
- T11 number check card
- T12 runs split after resume
- T13 hand-over panel
- T14 return form Save
- T15 fee form Save
- T16 event-detail link
- T17 Resume with this / Try again
- T18 resume error
- T19 reconnect
- T20 stream closed on leaving

**Scenarios (4.9)**
- SC1 choices table and charts
- SC2 what-if table and charts
- SC3 prepay or invest with chart
- SC4 warnings, not priced, assumptions
- SC5 empty state

**Refinance (4.10)**
- RF1 verdict and estimate line
- RF2 chips
- RF3 reasons, lock-in, teaser and incomplete notes
- RF4 cost table
- RF5 get-back table
- RF6 margin check
- RF7 break-even chart, with its loading and error states
- RF8 no-offer text
- RF9 empty state

**Explanation (4.11)**
- X1 paragraphs with engine figures
- X2 notes and assumptions
- X3 why recommended
- X4 ranking table
- X5 would-change and close-with
- X6 rule flags
- X7 estimate
- X8 checked panel and all figures
- X9 fallback tables
- X10 empty state

**Approval (4.12)**
- A1 recommendation card
- A2 other options
- A3 why-not notice
- A4 Approve with Confirm approval
- A5 Change… with the list, own plan and reason
- A6 Reject… with reason
- A7 Go back
- A8 personal-data refusal shown
- A9 decided record
- A10 See it on loan →
- A11 empty state

**Upload (4.13)**
- U1 samples list and Read this sample letter
- U2 PDF upload
- U3 photos upload (2 to 5)
- U4 hard-case list and Go (7)
- U5 mode line
- U6 reading banner
- U7 hand-over banner
- U8 scan banner
- U9 the paper with proof highlights
- U10 found / uncertain / missing / entered / failed states
- U11 Edit
- U12 Save
- U13 I checked it
- U14 Confirm these details (disabled until settled)
- U15 Confirmed
- U16 Cancel
- U17 Continue anyway? → I can't continue
- U18 old `/upload` address opens it

**New views**
- Y1 Try it banner
- Y2 8 cards
- Y3 Run it live (all 8, bonus saves the return)
- Y4 recorded replay
- Y5 Read a letter link
- W1 How it works sections and ring
- W2 Trust figures with sources and live health
- W3 Team links and emails
- W4 About five panels with the provider named

**Everywhere**
- G1 loading, error with Try again, empty, no-connection, not found
- G2 phones 320 to 430 px, no sideways scroll
- G3 landscape phones
- G4 reduced motion
- G5 keyboard and focus rings
- G6 no console errors

---

## 10. How it is checked
1. **The old screens' own tests keep passing** (`tests/backend/test_case_logic.py` and the rest of the 1,371).
2. **A contract test** reads the new site's JavaScript, lists every `/api` path and body it sends, and compares them with the old screens and the backend's routes. Anything missing or different fails.
3. **A browser check** runs against the real backend in demo mode and works through every row of section 9. It is rebuilt from the three old checks (`check_screens.js`, `check_case_screens.js`, `check_demo_cases.js`), which already press most of these on the old site.
4. **The 8 demo cases** are run through the new screens and compared with their stored records.
5. **The odd-case server** (`scripts/serve_fixtures.py`, already used for the old screens) is reused for:
   - hand-overs, failures, the cost cap and a bad text;
   - a slow trace with a dropped connection.
6. **Phones and laptops** at eight sizes, as the old case-screen check does.

---

## 11. Build order

| Step | What | Shown to you |
|---|---|---|
| 1 | Assets (cards, fonts, vendor files); port `format.js`, `case-logic.js`, `charts.js`; `api.js`; contract test | |
| 2 | Shell: splash, router, header, quick nav, picker, menu, footer, shared states | |
| 3 | Home: sphere, grid, lightbox portfolio | ✔ |
| 4 | Login (with setup preview) and the intro | ✔ |
| 5 | Portfolio, Loan, Rules, Events | ✔ |
| 6 | Case screens: Trace, Scenarios, Refinance, Explanation, Approval | ✔ |
| 7 | Upload | |
| 8 | Try it, How it works, Trust, Team, About | ✔ |
| 9 | Full browser check (section 9), demo cases, phones, reduced motion, Impeccable | ✔ |
| 10 | Hand-over: the site folder, the file list, what each setting in `config.js` means, **the QR reminder** | ✔ |
