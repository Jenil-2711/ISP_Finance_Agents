# What the two decks add to LoanPilot

Read on 20 Dec 2026. Only items that are **not done yet and can apply** are listed as to-do. Items already done are listed once, so nothing gets rebuilt. Nothing in the repository was changed.

- **Deck 1:** "Make your fintech website say wow" (51 slides): the cinematic, scroll-driven 3D website.
- **Deck 2:** "Where your app's data lives, and how an agent remembers" (67 slides): data homes, memory, checkpoints, hand-over.

---

## Deck 1: the website (this applies directly to tonight's 3D website)

### Already done in LoanPilot (keep as is)
- Every number on screen is labelled as the engine's; the data is made up and says so (screen 12 at `#/about`, footers).
- No "guaranteed" claims: the Explainer refuses "guaranteed" and "you must"; a switch is shown as "An estimate: confirm with your bank before you act."
- No RBI, bank or UPI logos; the lenders are fictional.
- Nothing is loaded from the internet: no Google Fonts, no CDN (deck slide 44: host fonts yourself).
- Hidden instructions in uploads are stopped.

### Not done yet: apply to the 3D website
| # | From the deck | What to do on our 3D site |
|---|---|---|
| W1 | Scroll-driven "flipbook" hero (slides 5, 22): one subject, the film plays only as you scroll | Hero section that scrubs frames, or a live 3D scene, as you scroll. Down plays forward, up plays back |
| W2 | Premium look (slide 6): one subject, one giant word plus an italic serif accent, a small glass card, a big "01", a thin menu, a scroll hint | Use these as the art direction. Fill the glass card with a **made-up** demo case (e.g. DC05: 171 months left, not 162) and label it as made up |
| W3 | Two frame sets (slides 20, 24): desktop frames, plus smaller phone frames under 700 px | If we use a film: frames/desktop and frames/phone. Short menu and no case card on phones |
| W4 | Still picture first; load frames only after the page appears | Poster image first, then lazy-load frames |
| W5 | Reduced motion (slides 24, 44): a still and no film for people who ask for it | `prefers-reduced-motion`: show the still, stop the 3D animation |
| W6 | Never flash more than 3 times a second | Check every animation |
| W7 | Keyboard and contrast (slide 44): every button reachable with Tab, a visible focus ring, text readable over the film | Visible `:focus-visible` rings and a darkened area behind text. Our current site has almost no focus styles (only `.fig:focus`) |
| W8 | Self-hosted fonts (slide 44) | If we use Inter Tight and Instrument Serif (both under the Open Font Licence), ship the font files with the site, not from Google |
| W9 | AI-made media label (slides 41, 45): keep the watermark, say on the page that the film is AI-made | If we use an AI picture or film: keep the watermark and add an "AI-generated" note |
| W10 | Live 3D layer (slide 30): three.js glowing points; Rapier falling coins into a jar | Fits LoanPilot well: points for the 1,000 borrowers, coins for "money saved". three.js is MIT, Rapier is Apache 2.0 |
| W11 | Installable web app (slides 32, 33): manifest, 192 and 512 px icons, a service worker that caches the page | Optional extra: make the 3D site installable. Not done in LoanPilot today |
| W12 | Design checks (slides 26 to 29): `npx impeccable detect index.html`; Hallmark (instructor only) | Run Impeccable on the finished site. Fix real problems, and say which findings are deliberate art direction |
| W13 | Licences (slide 42): MIT, Apache or BSD code; your own, CC0 or bought models; Open Font Licence fonts | Use only such assets; list them on the site's credits or about section |
| W14 | Finance claims (slide 43): label every demo number as made up; DPDP consent for any form | No contact or "book a demo" form unless it asks for consent. Label every number |

### Needs your decision (a guideline in deck 1)
- **Copying a motionsites.ai template.** Slide 42's note says: "Copying a design you admire, including a motionsites.ai template, is the commonest trap." Slide 5's note says "look, never copy". The "Never" column lists "their layout, words, pictures or code".
  - **Since you are using the prompt Motion Site itself provides:** check that your plan or the site's terms let you use the result in your own project. If they do, recreating it from their own prompt is using what you got, not copying.
  - **Either way, in the restructure step:** replace their words and pictures with ours, so the final site is LoanPilot's own.

---

## Deck 2: data and agent memory (mostly done already)

### Already done in LoanPilot (keep as is)
| Deck idea | Where it is in LoanPilot |
|---|---|
| A database (SQLite, one file) | `workflow/sqlite_store.py`, `loanpilot.db` |
| Keys in `.env`, never in code or the AI | `.env.example` (names only), secret scanner, D-035 |
| Narrow tools, not the database; the code decides whose rows come back | `agents/common.py` `own_loan` and `own_borrower` refuse any other borrower's loan; read-only tools and output gates |
| Uploads are data, not orders | Hidden-instruction screening, `untrusted.py` |
| Store little; no full account numbers | Masking before the AI and before any record (skill 02, D-031) |
| Case state with a fixed list of statuses | `workflow/cases.py` (new, analysing, waiting for approval, approved, changed, rejected, handed over, failed) |
| Experiences log | `trace` table and `run.jsonl` |
| Know-how in files | `skills/`, `CLAUDE.md`, the rule book |
| Checkpoints | `checkpoints` table; `recover` and `resume` (resume re-runs from the start by decision D-049, not from the last step) |
| Retry three times, then hand over | `agent.py` retry with waits of 2, 4 and 8 seconds, then hand-over with a checkpoint |
| A repeat does no harm (unique rules) | `UNIQUE` on decisions, baselines and checkpoints; a decision is final; news URLs are never read twice |

### Not done yet: could apply (note only, nothing changed)
| # | From the deck | Gap in LoanPilot | Worth it? |
|---|---|---|---|
| D1 | An upload lands in two places: the file in storage, a row in the database (slides 11, 12) | The Document Reader keeps confirmations as JSON in a temporary folder (`webapp.py:27-30`), so they are lost on restart, and no row records the letter | Low for the Expo. "Store little" argues for keeping no letter file at all |
| D2 | A hand-over names a person (slides 58 to 60: `needs_human`, assigned to Meera) | A hand-over says why and what is needed, but names no one | Small: in our product the person is the borrower. Show "Handed over to: you (the borrower)" |
| D3 | Facts carry a date so old ones can expire (slide 49) | The person's investment return and conversion fee are saved with `saved_at` but never expire | Low |
| D4 | Let users delete their data (slide 23) | No endpoint deletes a borrower's cases, decisions or facts | Low for a demo with made-up data; a good answer for the Q&A |
| D5 | Background jobs in a `jobs` table with a worker (slides 61 to 63) | Cases run in a thread pool; after a crash `recover` hands them over instead of finishing them | Low: the hand-over is the safer, decided behaviour |
| D6 | Logins with Supabase Auth; Postgres; private storage buckets; row-level security; pgvector (slides 25 to 43) | None: a borrower picker, SQLite, no vector search | Not for tonight. After the Expo (the deck itself says "online later") |
| D7 | Chats in a `messages` table (slides 17, 46) | No chat feature | Only if we add a chat |

Nothing in deck 2 is required for the 3D website. D2 is the one cheap idea that would show on screen.
