# LoanPilot 3D website: the structure

> **Replaced by [05-site-structure-final.md](05-site-structure-final.md)** on 20 Dec 2026 (via 04). Its design details (sections 4 to 6, 9) are still referred to from 05.

Written 20 Dec 2026, before any code. It takes the approved recreation of the Ethan Vale archive (`3d-website/recreation/index.html`) as the reference, and fits LoanPilot into it.

It follows:
- the owner's seven guidelines (`02-guidelines.md`);
- the two decks (`01-what-the-two-decks-add.md`);
- the four answers given on 20 Dec:
  - **Home:** a sphere of the demo borrowers.
  - **Intro:** a live 3D intro made in code.
  - **Data:** a static site that replays real stored runs.
  - **Card images:** our real app screenshots.

---

## 1. The idea in one paragraph

The reference is an archive you look *into*: a sphere of photographs, a title at its centre, and one photo opened at a time. LoanPilot becomes the same kind of object. The sphere is a **portfolio of borrowers**. Each card is a real screen from our working app, showing a real case the agents ran for one of the eight demo borrowers. Open a card and that borrower's portfolio and case open in the lightbox. The figures come from our engine, with every figure marked as the engine's.

Around this home sit four more pages in the same black, serif, quiet style, matching guidelines 3 to 6:
- **How it works:** educate.
- **Try it:** the sandbox.
- **Trust:** how it was tested and where it falls short.
- **Team:** who built it, and the resources.

A **login page** (Supabase Auth) is always the first thing a visitor sees.

---

## 2. The journey

```
open the link
  └─ Splash ("Loan Pilot", a real loading bar, "Reimagining Finance · 2026")
       └─ Login page  ← always first (guideline 7)
            │   pitch, short demo loop, team name, Try it  → an attendee who never signs in still knows what it is (guideline 2)
            │   sign up / sign in (Supabase Auth)
            └─ Intro (live 3D, ~5 s, Skip): 1,000 points of light, one per borrower, gather into a ring
                 └─ Portfolio home: the sphere of borrowers (revealed exactly like the reference's sphere after its film)
                      ├─ drag to rotate · scroll to move closer · grid view · open a card (lightbox = a borrower's portfolio)
                      └─ Menu: Portfolio · How it works · Try it · Trust · Team · Sign out
```

**Why the intro plays after login, not before.**
- You asked for the login page to be the very first thing.
- The reference's real magic is its film → sphere hand-off.
- So signing in *triggers* the intro, and the intro dissolves into the sphere, exactly as the eye film did.

A returning visitor who is already signed in goes splash → intro → home. **Skip**, or reduced motion, jumps straight to home.

---

## 3. What stays, what changes, what is new

### Kept from the reference (the effects that make it)

| Reference element | Kept as |
|---|---|
| Splash: wordmark, 1 px loading bar driven by real progress, small tag | **Loan*Pilot***, bar driven by our real assets, tag "Reimagining Finance · 2026" |
| Black ground, Playfair Display + Inter, `--ink #f4f2ef`, vignette, quiet chrome | Same, but the fonts are **self-hosted** (deck 1, slide 44: no Google servers) |
| Fibonacci sphere of 21 cards, title at its exact centre, counter-rotated title | Same maths and layers, including the `preserve-3d` fix to the title |
| Drag to rotate with momentum, no auto-rotation, ±32° pitch, 16vh scroll dolly, depth wash | Same |
| Grid toggle, flat grid with hover captions | The **portfolio grid**: all 21 screens, grouped by borrower |
| FLIP lightbox that grows from the card | The **borrower portfolio panel** (section 5.3) |
| Full-screen menu with a clip-path wipe, giant serif links | Our five pages plus Sign out; emails in the corner block |
| Header with `mix-blend-mode: difference`, two-bar menu icon to X | Same |
| Bottom-left bio card, bottom-right colophon, centre cue "Drag to rotate" | Product card (logo, pitch), colophon "Synthetic data · Not financial advice", same cue |
| Custom cursor dot that widens on targets | Same |
| All breakpoints (900, 768, 640, 380, landscape under 520 px high), safe areas, reduced motion | Same, plus a keyboard path through the sphere (section 9) |

### Changed

| Reference | LoanPilot |
|---|---|
| Ethan Vale, wildlife | LoanPilot, loans: every word is ours |
| 21 CloudFront photos | 21 cropped screenshots from our own app (section 6) |
| HEVC eye film | Live 3D intro drawn in code: no film file, no AI watermark, plays everywhere (the HEVC film did not play in every browser) |
| Headline "I See Through the Wild" | **"See the Loan Behind the EMI"** (five words, same length and rhythm). Alternatives: "Every Loan, Seen Clearly" · "Your Loan, Re-planned" |
| One page | Six views: login, home, How it works, Try it, Trust, Team |
| Google Fonts | Font files shipped with the site |

### New (not in the reference)

| New part | For guideline |
|---|---|
| Login page with Supabase Auth, and a guard on every other view | 7 (and 2) |
| How it works: the agent route as a 3D diagram, tools, data, where a person approves | 3 |
| Try it: a sandbox that replays real agent runs on synthetic data, step by step | 4 |
| Trust: tests, accuracy, cost, speed, what it gets wrong, controls, disclaimer | 5 |
| Team: people, repo, slides, one-pager, emails, a QR space | 6 |
| A disclaimer line on every view | 5, deck 1 slide 43 |

---

## 4. The six views

Routes use the URL hash (`#login`, `#home`, `#how`, `#try`, `#trust`, `#team`). Every route except `#login` needs a signed-in session; without one, it goes to `#login`.

### 4.1 Login (`#login`): the first thing anyone sees
- **Background:** a slow, dim field of 1,000 points of light (one per synthetic borrower) drifting in 3D, behind a dark glass panel. It is the same scene the intro starts from, so signing in continues the motion.
- **Left half: advertise (guideline 2).**
  - "Loan*Pilot*" wordmark.
  - The pitch in one sentence: **"An AI agent that plans your loan, re-plans it when life changes, and tells you when switching lenders really saves money: built for Indian borrowers with home, car, education, personal and small-business loans."**
  - A **6-second silent loop** of the app: 4 to 5 real screenshots crossfading (trace → verdict → explanation → approval), labelled "Real screens, synthetic data".
  - "Team LoanPilot · Jenil Charadva and Jay Patel · Ahmedabad University".
  - A **Try it** button. It brings the sign-up form into focus, with "Free, takes 20 seconds: sample data only".
- **Right half: the form.**
  - Email, password (shown or hidden), Sign in / Create account tabs, Forgot password.
  - Errors in plain words: "That password is not right", "Check your inbox to confirm your email".
  - A line: "Use any email. Never enter real loan or account details anywhere on this site."
- **Phone:** stacked, form first, pitch under it.
- **Setup state:** while the Supabase keys in `config.js` are still placeholders, the form says "Login is not set up yet" and offers **"Preview without login (setup only)"**. That button disappears automatically once the keys are filled in, so the team can build and test before Supabase is ready.

### 4.2 Portfolio home (`#home`): the sphere of borrowers
- **Exactly the reference's archive behaviour.** The 21 cards are real screens from the **8 demo borrowers' cases** (allocation in section 6).
- **Centre headline:** "See the Loan Behind the EMI".
- **Bottom-left product card:**
  - a small square LoanPilot mark;
  - **LoanPilot**;
  - "Five AI agents read your loan, re-plan it when life changes and check whether switching lenders pays. Every number comes from tested code; you decide."
- **Bottom-right colophon:** "Synthetic data · Not financial advice".
- **Centre cue:** "Drag to rotate".
- **Scroll 16vh:** the camera moves closer, the product card hides, and the grid button appears.
- **Click a card:** the lightbox opens that borrower's portfolio (5.3).
- **Grid view:** a flat grid of the 21 screens. The caption is the borrower and what the case shows, e.g. "B0005 · The tenure stretches after a rate hike".
- **Small story strip** under the cue, after the reveal. Three lines in turn, like deck 1's scroll story:
  1. "The rate rose on 4 December."
  2. "The EMI stayed the same."
  3. "LoanPilot found 171 months left, not 162."
  
  These are DC05's engine figures.

### 4.3 How it works (`#how`): educate (guideline 3)
Written for someone outside finance. One long page in the same style, scroll-driven, with a sticky 3D diagram.
1. **The finance task, in plain words** (3 short lines and one picture):
   - "Your EMI is not the cost of your loan."
   - "When the rate, your income or the market changes, the right plan changes."
   - "LoanPilot works out the new plan, and whether switching lenders really pays after the fees."
2. **The agents' route as a 3D diagram.** Six glass nodes on a slowly turning ring, the same card style as the sphere:
   - **Document Reader:** reads your sanction letter, quotes where each value came from, and you confirm.
   - **Refinance Monitor:** watches rates and news, and decides Switch, Stay, Negotiate or Wait from the engine's checks.
   - **Scenario:** prices the what-ifs.
   - **Planner:** recommends only the engine's first choice.
   - **Explainer:** writes the words; code fills every figure.
   - **You:** Approve, Change or Reject.
   
   As you scroll, the camera moves from node to node and a line of light carries a case along the route. The **number check** sits as a gate before You.
3. **The routes per event**, as a simple step diagram:
   - rate change: Monitor → Scenario → Planner → Explainer → You;
   - bonus and income change: Scenario → Planner → Explainer → You;
   - new offer: Monitor → Explainer → You.
4. **Tools and data.**
   - 26 read-only tools (EMI, schedule, total cost, break-even, switching cost, rule checks …).
   - 49 skills.
   - The engine: decimal arithmetic.
   - Dataset v1: 1,000 borrowers, 1,483 loans, 16 lenders, 216 offers, all synthetic.
   - The real RBI repo-rate history.
   - The news search engine: 29 sources, every number checked in code.
5. **Where a person must approve.** One clear panel:
   - Nothing happens until you approve.
   - LoanPilot can't move money, apply for a loan or switch a lender.
   - A value only you can give (the expected return, a lender's fee) is asked for, never guessed.
6. **Principle, set large:** "The AI reasons. Code enforces. You decide."

### 4.4 Try it (`#try`): the sandbox (guideline 4)
- **A banner that never leaves the page:** "Synthetic data only. These borrowers are made up. Never enter real account or loan details."
- **Pick a case:** 8 cards (the same screens as the sphere) with one line each: "DC01 · A switch that pays" … "DC08 · Rules for a small business".
- **The replay**, three columns on desktop, stacked on a phone:
  1. **Input:** the borrower, the loan, the event ("A rate change on 4 Dec 2026"), and what the person gave (e.g. "expects 7% a year after tax").
  2. **The agents' steps:** the real stored trace, played back step by step.
     - Each step names the agent and the tool, with an elapsed-time bar.
     - Controls: Play · Pause · Step · Restart, and speed 1× or 2×.
     - "Show the engine's result" opens the raw figures, as on our trace screen.
  3. **Output:**
     - the recommendation;
     - the options table;
     - the explanation, with every figure underlined as "engine figure";
     - the rule notes and the estimate note.
- **Then you decide:** Approve · Change · Reject buttons that record the choice **only in this browser** and say so ("Recorded here only. Nothing is sent and nothing moves money.").
- **A second tab, "Read a letter":** the Document Reader on our sample letters (stored outputs, no upload of real letters):
  - a clean letter: 16 fields, each with its quoted sentence;
  - a letter missing a field: blocked from confirmation;
  - **a letter with a hidden instruction: stopped.**
- **A short line:** "This replays real runs of our agents, stored from the app. The full app runs the same agents live."

### 4.5 Trust (`#trust`): why it is credible (guideline 5)
Big figures set large, each with one plain sentence and its source.

| Block | Content (all from the repo's measured results) |
|---|---|
| How we tested it | **1,371 automated tests, all passing.** Per-skill runs. Independent reviews of every agent; every finding fixed with a test. The 8 demo cases re-run against their stored records |
| Accuracy | **21,302** explanation figures checked against the engine: none differ. Sanction letters: **960 of 960** fields, **307 of 307** difficult letters handed over correctly. Scans: **936 of 944**, and no wrong value ever shown as found |
| Speed | The Refinance Monitor over **all 1,483 loans** in 94 s, **median 44 ms** a case, **0 crashes** |
| Cost | Caps of **₹50 a case and ₹500 a day**. The live AI runs on Gemini's free tier (₹0) |
| What it gets wrong (stated plainly) | The accuracy figures were measured with a scripted stand-in for the AI, not the live model. A Negotiate verdict can't be shown on this data. Dates only on days 1 to 28. GST rests on secondary sources. Scans were measured on pictures made in code; handwriting is not read. The loans are synthetic |
| Controls and limits | Read-only tools, number check before any proposal, personal data hidden before the AI sees anything, hidden instructions stopped, every failure handed to a person with a saved checkpoint, cost caps, no action without approval |
| Disclaimer | "LoanPilot is an educational project. It is not financial advice. Every result is an estimate: confirm with your bank and a qualified adviser before you act." |

A small 3D touch: a field of **1,483 points**, one per loan, coloured by the batch run's verdict (Stay, Switch, Wait), slowly turning. These are real counts from the batch run. Hover shows the count, not invented data.

### 4.6 Team (`#team`): who built it (guideline 6)
- **Jenil Charadva** (@Jenil-2711) and **Jay Patel** (@JaY03100): two cards with monogram initials (photos only if you send them).
- **Course:** Reimagining Finance with Agentic AI, Ahmedabad University, Professor Arun Gupta. **Expo: 24 Dec 2026.**
- **Resources:** the repository (github.com/Jenil-2711/ISP_Finance_Agents), the slides as a PDF and the one-pager as a PDF, shipped with the site as downloads.
- **Contact:** jenilchardva11@gmail.com · jay.p.11@ahduni.edu.in, as text and as mail links.
- **QR code:** a reserved square, "Scan for this site". **The team makes it** (reminder at the end of the build).

### 4.7 On every view
- The header: wordmark and menu.
- A footer line: "Synthetic data · Not financial advice · An estimate: confirm with your bank". It links to the full disclaimer, which sits on Trust.
- The cursor and the vignette.

---

## 5. Components in detail

### 5.1 Splash
`Loan<em>Pilot</em>` in Playfair. The 1 px bar fills with real progress: 21 card images, the fonts, the 3D scripts and the data files. The tag reads "Reimagining Finance · 2026". It holds at least ~1.1 s and at most 9 s, like the reference.

### 5.2 Intro (after sign-in)
- **Made with three.js** (MIT, a pinned file shipped with the site, nothing from a CDN).
- **About 5 s:**
  1. 1,000 points drift.
  2. They gather into a ring.
  3. The ring tilts into the sphere's position.
  4. A black veil fades.
  5. The sphere is revealed, already laid out.
- **Skip button**, same style as the reference.
- **Reduced motion:** no intro.
- **No WebGL:** a static gradient, then the reveal, like the reference's `.novideo`.
- Nothing flashes more than three times a second.

### 5.3 Lightbox: a borrower's portfolio
It grows from the clicked card (FLIP), as in the reference. Contents:
- **The screen itself,** large: the card's screenshot, at full resolution.
- **Title and place lines** become the borrower and their case, e.g. "B0005 · salaried · ₹1,50,000 a month" / "The tenure stretches after a rate hike".
- **Portfolio figures** from the engine:
  - EMI burden;
  - spare money each month;
  - each loan as one row: type · rate (benchmark + spread) · EMI · balance · months left.
- **The case result:** recommended option, one key figure (e.g. "171 months left, not 162"), and the estimate note.
- **Buttons:** Replay this case (opens Try it on this case) · Close.

### 5.4 Menu
- Giant serif links: **Portfolio · How it works · Try it · Trust · Team**.
- A small **Sign out** under them.
- Corner block: "Team LoanPilot · Ahmedabad University", then the two emails.

### 5.5 Login guard
- On load:
  - session present → `#home`;
  - no session → `#login`.
- After sign-in or sign-up: the intro, then `#home`.
- Sign out returns to `#login`.
- **Plain statement for the team:** this is a front-end login on a static site. It decides who sees the pages, but anyone could read the site's files directly. That is fine here, because everything on the site is synthetic and public. Nothing secret is ever put on it.

---

## 6. The 21 sphere cards

Each card is a real screenshot, cropped to 3:2 from the top of the page, so the case title and the key result show. It is made at two sizes (desktop and phone), as WebP.

| Borrower | Case | Cards | Screens used |
|---|---|---|---|
| B0001 | DC01 · a switch that pays (₹7,91,344.70 saved, break-even month 15) | 3 | refinance verdict, explanation, approval |
| B0002 | DC02 · stay: only 11 months left | 2 | refinance verdict, explanation |
| B0003 | DC03 · prepaying a fixed loan costs ₹3,966.19 | 3 | scenarios, explanation, rules |
| B0004 | DC04 · bonus: prepay or invest | 3 | scenarios (side by side), explanation, approval |
| B0005 | DC05 · 171 months left, not 162 | 3 | trace, scenarios, explanation |
| B0006 | DC06 · the cheapest offer is a teaser | 2 | refinance verdict, explanation |
| B0007 | DC07 · three loans, which one first | 3 | explanation (ranking), rules, approval |
| B0008 | DC08 · a business loan's charges break rule R5 | 2 | rules panel, explanation |

Total: **21**. One card is portrait, as "Left Behind" is in the reference: the full-height phone screenshot of the DC05 trace, a natural tall card.

---

## 7. Data: every number from the engine

The site is static. One build script, `export_site_data.py` (kept beside the site, not in the repo), runs our own code and writes JSON:

| File | From | Used by |
|---|---|---|
| `data/borrowers.json` | `LoanPilotService.borrower_overview`, `loan_overview`, `rate_story` for B0001 to B0008 | Lightbox portfolio |
| `data/cases/DC01.json` … `DC08.json` | `demo-cases/DC0x/record.json` (the stored real runs) | Sandbox replay, lightbox result |
| `data/letters.json` | The Document Reader run on 3 sample letters (clean, missing field, hidden instruction) | Try it, "Read a letter" |
| `data/trust.json` | Measured figures from the repo's reports (tests, accuracy, batch run), each with its source path | Trust |
| `data/points.json` | Counts per verdict from the batch run (1,054 Stay, 22 Switch, 278 Wait, 129 handed over) | Trust 3D points |

**Rules:**
- The site's JavaScript never calculates money. It only shows the engine's text, the same rule as our app.
- The demo-case values only a person gives (7% after tax, the amounts) are shown as "the person's own figures".

---

## 8. Files

```
3d-website/site/                 (not committed; the team deploys this folder as it is)
  index.html                     shell: splash, intro, login, the five views, lightbox, menu
  css/site.css                   one stylesheet (the reference's tokens and breakpoints, extended)
  js/config.js                   SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY: the one place the team pastes its keys
  js/auth.js                     Supabase sign up, sign in, sign out, the guard, the setup preview
  js/router.js                   hash routes and the transitions between views
  js/sphere.js                   the reference's sphere, drag, dolly, grid, lightbox (CSS 3D, as in the reference)
  js/intro.js                    the three.js intro and the login background points
  js/how.js                      the How it works 3D diagram and scroll steps
  js/sandbox.js                  the case replay and the letter demo
  js/trust.js                    the Trust figures and the 1,483 points
  vendor/three.module.min.js     three.js (MIT), pinned, shipped with the site
  vendor/supabase.min.js         supabase-js v2 (MIT), pinned, shipped with the site
  fonts/                         Playfair Display and Inter, WOFF2 (Open Font Licence)
  img/cards/                     21 card images, desktop and phone sizes
  img/loop/                      the login page's 5 loop frames
  data/                          the JSON files in section 7
  files/                         LoanPilot_Expo_Presentation.pdf, LoanPilot-one-pager.pdf
  LICENSES.txt                   three.js, supabase-js and font licences (deck 1, slide 42)
```

The reference was one file. Ours needs several, for the data, images, fonts and the two libraries. It stays plain HTML, CSS and JavaScript, with no framework and no build step, so the team can deploy the folder to any static host.

---

## 9. Quality rules (from the guidelines and deck 1)

- **Premium, not AI slop (guideline 1):**
  - one subject per view, huge type, quiet details;
  - no stock icons, no gradients-on-everything, no emoji;
  - motion only where it means something: the sphere, the intro, the agent route.
- **Phones:**
  - smaller card images on screens under 700 px;
  - the reference's breakpoints;
  - no sideways scrolling at 320 px.
- **Reduced motion:** no intro, a still sphere (drag still works), no scroll story, the grid shown as the default.
- **Keyboard and screen readers:**
  - every control reachable with Tab, with a visible focus ring;
  - arrow keys rotate the sphere;
  - Enter opens the card in front;
  - the lightbox traps focus, and Escape closes it.
- **Contrast:** body text at least 4.5:1 on black. The amber accent is not used (deck 1's Impeccable finding).
- **Finance rules (deck 1, slide 43):**
  - no "guaranteed", no promised returns;
  - no bank, RBI or UPI logos;
  - every demo number labelled synthetic;
  - no form collects personal data except the login email, and the login says what it is for.
- **Licences:** only MIT, Apache or OFL code and fonts, listed in `LICENSES.txt`. Every image is our own screenshot.
- **Performance:**
  - first paint under 3 s on a laptop;
  - images lazy-decoded as in the reference;
  - three.js loaded only for the intro, login and Trust views.
- **A final check:** `npx impeccable detect`; fix real problems and say which findings are deliberate art direction.

---

## 10. Build order for tonight

| Step | What | Check |
|---|---|---|
| 1 | Export the data and cut the 21 card images | JSON figures equal the stored records; 21 images at two sizes |
| 2 | Shell: splash, router, menu, header, footer, fonts | All six routes reachable; breakpoints |
| 3 | Portfolio home: the sphere with our cards, the lightbox portfolio, the grid | The reference's 41 checks, adapted, still pass |
| 4 | Login with Supabase, guard, setup preview | Guard blocks every route; preview only while keys are placeholders |
| 5 | Intro (three.js) and the login background | Hand-off to the sphere without a jump; Skip; reduced motion; no WebGL |
| 6 | Try it: case replay and letter demo | All 8 cases replay; synthetic-data banner always shown |
| 7 | How it works and Trust | Every figure has a source; plain words |
| 8 | Team | Links and emails right; QR space |
| 9 | Polish: keyboard, phones at 320 to 430 px, landscape, Impeccable check | No console errors; no sideways scroll |
| 10 | Hand-over | The folder, the setup steps for Supabase, the deploy note, **the QR reminder** |

Each step is checked in a real browser here before the next begins, and shown to you at steps 3, 5, 6 and 9.

---

## 11. Small things you can change at any time (defaults chosen)
- **Headline:** "See the Loan Behind the EMI" (alternatives above).
- **Splash tag:** "Reimagining Finance · 2026".
- **Team cards:** initials only, unless you send photos.
- **Optional extra, only if time allows:** the site installable as an app (deck 1: manifest, icons, offline cache).
