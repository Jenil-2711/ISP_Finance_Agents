# Website structure

**Structure only. Nothing on this page is built yet** except where a row says "Built". It describes which pages the LoanPilot website has, what is on each one, and where every button goes. The detailed design of screens 1 to 12 stays in [screens.md](screens.md) and [user-flow.md](user-flow.md); this page puts them into one site with a public front, a login with **TOTP MFA**, and the signed-in app.

Written 19 Dec 2026.

## What the website is for (project summary)

LoanPilot is an AI agent that **plans a loan, re-plans it when life changes, and says whether switching lenders really saves money**. The borrower uploads a sanction letter, confirms its 16 details, then sees events (rate change, income change, bonus, new offer, a question) analysed by five agents: Document Reader, Refinance Monitor, Scenario, Planner, Explainer. Every number comes from the tested engine, never from the AI. The person approves, changes or rejects every decision. Principle: **the AI reasons, code enforces, humans decide.** All data is made up (dataset v1).

## A decision to note: login is new

Until now the design has **no login**: the borrower is the only user, and the top bar has a **borrower picker** for the demo (screens.md, "On every screen"). Adding TOTP MFA changes that:

- After login, the account is linked to **one borrower ID**, and the app shows only that borrower. The borrower picker stays only in **demo mode** (for the Expo, so the 8 demo cases can be shown).
- The account holds no real personal data: a username, a password hash and a TOTP secret. **No email and no phone number**, which fits the privacy rule that borrowers are identified by ID only. (TOTP needs no phone number or SMS.)
- This does not go against ADR 0001 or any decision in `docs/adr/`. It should be recorded as a new decision (D-0xx) before it is built.

## Site map

```
PUBLIC (no login)
├── /                      Landing page
├── /how-it-works          How LoanPilot works
├── /about                 About the project and the team
├── /privacy               Disclaimer and privacy (screen 12, full page)
└── /login                 Login, step 1: username + password
      ├── /login/verify     Login, step 2: 6-digit TOTP code
      ├── /login/recovery   Use a recovery code instead
      └── /signup           Create an account (demo accounts only)
            └── /mfa/setup   Set up the authenticator app (QR code)
                  └── /mfa/recovery-codes   Save recovery codes

SIGNED IN (login + TOTP passed)
├── /app#/portfolio        1  Portfolio home            Built
├── /app#/loan/<id>        2  Loan detail               Built
├── /app#/events           3  Event simulator           Built
├── /upload                9  Upload a letter, confirm  Built
├── /app#/case/<id>/trace  4  Live agent trace
├── /app#/case/<id>/compare 5 Scenario comparison
├── /app#/case/<id>/refinance 6 Refinance view
├── /app#/case/<id>/explain 7 Explanation panel
├── /app#/case/<id>/decide 8  Approval bar (also docked on 5, 6, 7)
├── /app#/rules/<loan>    10  Rules panel
├── /app#/cases            Cases list (all cases and decisions)
├── /app#/handover/<case> 11  Hand-over and error states
└── /app#/account          Account and security (TOTP, recovery codes, log out)

On every page: footer = screen 12 (not financial advice · all data made up · personal data hidden · demo model or live AI)
```

Today the built app lives at `/` (portfolio). With a public landing page it moves to `/app`; `/upload` and every `/api/...` route need a signed-in session.

## Navigation map (where each button goes)

```
                     ┌──────────── Landing (/) ────────────┐
                     │ [Get started] [Log in] [See a demo]  │
                     └──┬──────────────┬──────────────┬─────┘
                        │              │              │
                   /signup         /login        /login (demo account hint)
                        │              │
                  /mfa/setup     /login/verify ──(code ok)──┐
                        │              │                    │
          /mfa/recovery-codes   /login/recovery ──(ok)──────┤
                        │                                   ▼
                        └──────────────(done)──────> Portfolio home (1)
                                                            │
        ┌──────────────────────┬────────────────────┬───────┴──────────┐
        ▼                      ▼                    ▼                  ▼
 Loan detail (2)       Event simulator (3)    Upload letter (9)    Cases list
  │ [Simulate]──> (3)       │ [Analyse]           │ [Confirm]──> Loan detail (2)
  │ [Refinance?]──> start   │ [Check offers]      │ [Cancel] ──> Portfolio (1)
  │     case ──> (4)        │ [Prepay or invest]  │ hand-over ──> (11)
  │ [Rules]──> (10)         │ [Which loan first]  │
                            ▼
                   Live agent trace (4)
                            │ (case reaches waiting_for_approval)
            ┌───────────────┼────────────────┐
            ▼               ▼                ▼
   Scenario comparison(5) Refinance view(6) Explanation(7)
            └───────────────┼────────────────┘
                            ▼
                    Approval bar (8)
       [Approve] [Change…] [Reject…] ──> decision saved ──> Loan detail (2)
                                                   (approved plan = new baseline)

 Any step that stops ──> Hand-over (11): [Resume from checkpoint]──> (4)  [Take over]──> Portfolio (1)
```

## Public pages

### Landing page `/`

```
┌───────────────────────────────────────────────────────────────────────┐
│ LoanPilot          How it works · About · Privacy        [Log in]     │
├───────────────────────────────────────────────────────────────────────┤
│ HERO                                                                  │
│ "Plans your loan, re-plans it when life changes,                      │
│  and tells you when switching lenders really saves money."            │
│ [Get started]  [Log in]  [See a demo]                                 │
├───────────────────────────────────────────────────────────────────────┤
│ THREE CARDS                                                           │
│ Plan the loan        Re-plan on change         Switch or stay?        │
│ total cost, not EMI  rate, income, bonus       after fees and charges │
├───────────────────────────────────────────────────────────────────────┤
│ PRINCIPLE: The AI reasons · Code enforces · You decide                │
├───────────────────────────────────────────────────────────────────────┤
│ QUESTIONS IT ANSWERS (from the README)                                │
│ · Which offer is cheapest over its whole life?                        │
│ · Longer tenure or bigger EMI?                                        │
│ · Prepay with my bonus, or invest it?                                 │
│ · Does moving my loan still save money after charges?                 │
├───────────────────────────────────────────────────────────────────────┤
│ FOOTER (screen 12)                                                    │
└───────────────────────────────────────────────────────────────────────┘
```

| Button | Goes to |
|---|---|
| Get started | `/signup` |
| Log in | `/login` |
| See a demo | `/login` with the demo account named on the page (Expo) |
| How it works · About · Privacy | `/how-it-works` · `/about` · `/privacy` |

### How it works `/how-it-works`

Sections: the flow in one line (enter loan → compare → pick → monitor → alert); the five agents, one card each (what it does, what it never does); "every number comes from tested code" with the ✓ engine mark; "only you decide" with the approval bar; what happens when it stops (hand-over). Button at the end: [Get started] → `/signup`.

### About `/about`

The course (Reimagining Finance with Agentic AI, Ahmedabad University), the team, the Expo date (24 Dec 2026), the made-up dataset (1,000 borrowers, 1,483 loans, 16 lenders, 216 offers) and the only real data (RBI repo rate history).

### Privacy and disclaimer `/privacy` (screen 12, full page)

Educational, not financial advice · all data made up · name, PAN and account numbers are hidden before any AI reads a letter · nothing is sent to any bank · demo model or live AI · what the account stores (username, password hash, TOTP secret, borrower ID; no email, no phone).

## Login with TOTP MFA (structure only)

TOTP = a 6-digit code that changes every 30 seconds, made by an authenticator app (Google Authenticator, Microsoft Authenticator, Authy, 1Password and similar) from a secret shared once through a QR code. MFA is **required** for every account: there is no way into the app without it.

### Flow

```mermaid
flowchart TD
  A[/login: username + password/] -->|wrong| A
  A -->|right, MFA set up| B[/login/verify: 6-digit code/]
  A -->|right, MFA not set up yet| S[/mfa/setup/]
  B -->|code ok| P[Portfolio home]
  B -->|wrong code| B
  B -->|5 wrong tries| L[Locked for 15 minutes]
  B -->|Lost your device?| R[/login/recovery/]
  R -->|recovery code ok, code is used up| P
  U[/signup/] --> S
  S -->|first code ok| C[/mfa/recovery-codes/]
  C -->|I saved them| P
```

### Page 1: `/login` — username and password

```
┌──────────────── Log in to LoanPilot ────────────────┐
│ Username   [                         ]              │
│ Password   [                         ] [show]       │
│ [Log in]                                            │
│ No account? Create one        Forgot password? *    │
│ ─────────────────────────────────────────────────── │
│ Demo for the Expo: use the demo account shown here  │
└─────────────────────────────────────────────────────┘
```
- [Log in] → `/login/verify` (or `/mfa/setup` if the account has no TOTP yet).
- Wrong username or password: one message, "Username or password is wrong" (it never says which).
- \* With no email on the account, a forgotten password is reset by an admin, or by a recovery code plus a TOTP code. Decide before building.

### Page 2: `/login/verify` — the TOTP code

```
┌──────────── Enter the code from your app ───────────┐
│ Open your authenticator app and type the 6-digit    │
│ code for LoanPilot.                                 │
│        [ _ ][ _ ][ _ ]  [ _ ][ _ ][ _ ]             │
│ [Verify]                                            │
│ ☐ Trust this browser for 30 days (optional)         │
│ Lost your device? Use a recovery code               │
│ [Back to log in]                                    │
└─────────────────────────────────────────────────────┘
```
- [Verify] → Portfolio home. Wrong code: "That code didn't work. Check your app and try again." with tries left.
- The page is reachable only right after a correct password (a short-lived "half signed-in" state); it expires after 5 minutes → back to `/login`.

### Page 3: `/login/recovery` — recovery code

One box for a recovery code (e.g. `ABCD-EFGH`), [Use code] → Portfolio home, with a banner "You used a recovery code. N left. Set up your authenticator again in Account." Each code works once.

### Page 4: `/signup` — create an account

Username, password, password again, and (demo only) which borrower ID the account is for. [Create account] → `/mfa/setup`. For the Expo, accounts may be created by the team instead of by sign-up; the page can then be hidden.

### Page 5: `/mfa/setup` — set up the authenticator

```
┌───────────── Set up two-step login ─────────────────┐
│ 1. Install an authenticator app on your phone.      │
│ 2. Scan this QR code with it:                       │
│        ┌──────────┐                                 │
│        │ QR CODE  │   Can't scan? Type this key:    │
│        └──────────┘   XXXX XXXX XXXX XXXX           │
│ 3. Type the 6-digit code the app shows:             │
│        [ _ ][ _ ][ _ ]  [ _ ][ _ ][ _ ]             │
│ [Turn on two-step login]                            │
└─────────────────────────────────────────────────────┘
```
- The QR code holds an `otpauth://totp/LoanPilot:<username>?secret=...&issuer=LoanPilot` link. It is drawn on the page itself (the screens load nothing from the internet).
- MFA is switched on only after the first code is right → `/mfa/recovery-codes`.

### Page 6: `/mfa/recovery-codes` — save recovery codes

Ten one-time codes, shown once, with [Download as text] and [Copy]. [I saved them] (needs a tick box "I have saved these codes") → Portfolio home.

### Account and security `/app#/account` (signed in)

Username, linked borrower ID, "Two-step login: on", [Set up a new authenticator] (asks for a current code first) → `/mfa/setup`, [Make new recovery codes] (asks for a code) → `/mfa/recovery-codes`, trusted browsers with [Forget], [Log out] → `/login`.

### Rules for the login (to check when it is built)

- Passwords stored only as a slow hash; the TOTP secret stored encrypted, never shown again after setup, never logged, never sent to the AI.
- Codes: 6 digits, 30-second step, one step either side allowed for clock drift; the same code is not accepted twice.
- 5 wrong codes lock the account for 15 minutes; wrong passwords are rate-limited too.
- Session cookie: HttpOnly, Secure, SameSite; signed-in session ends after inactivity; [Log out] ends it at once.
- Every `/api/...` route and `/upload` refuses a request with no signed-in session; an account sees only its own borrower's loans and cases.
- The login pages follow the screens' rules: plain JavaScript, no build step, nothing loaded from the internet, never a blank error screen.

## Signed-in app

### The shared frame (every signed-in page)

```
┌──────────────────────────────────────────────────────────────────────────┐
│ LoanPilot  Portfolio · Loan · Events · Upload a letter · Cases · Rules   │
│                                  [Borrower ▾ demo only]  [Account ▾]     │
├──────────────────────────────────────────────────────────────────────────┤
│                              PAGE CONTENT                                │
├──────────────────────────────────────────────────────────────────────────┤
│ Not financial advice · All data made up · Personal data hidden · Demo AI │
└──────────────────────────────────────────────────────────────────────────┘
```
Account menu: Account and security · Log out. (Today's top bar is `shell.js`; Cases, Rules, Account and Log out are the additions. Trace has no tab of its own: you reach it from a case.)

### Page by page

| # | Page | What is on it | Buttons and where they go |
|---|---|---|---|
| 1 | Portfolio home (Built) | Loans table, balances, EMI share of income, spare money, affordability, next-reset warnings, recent cases | [Open] a loan → 2 · [Upload a letter] → 9 · [Start an event] → 3 · a case → its trace (4) or result |
| 2 | Loan detail (Built) | Rate = benchmark + spread, EMI, balance, months left, total cost; charts: balance over time, interest vs principal, EMI vs tenure | [Simulate a change] → 3 · [Is switching worth it?] → starts a `new_offer` case → 4 · [Rules for this loan] → 10 · [Back] → 1 |
| 3 | Event simulator (Built) | Benchmark changes with [Analyse this change], income change, bonus (asks the expected return and before/after tax), check offers for a loan, which loan first, upload a letter, cases you started | Any start button → creates a case → 4 · [Upload a letter] → 9 |
| 9 | Upload and confirm (Built) | Letter beside 16 fields: found / uncertain / missing, proof sentences | [Check again] stays · [Confirm] (only when every field is settled) → 2 for the new loan · [Cancel] → 1 · stop → 11 |
| 4 | Live agent trace | Each step: agent, tool, result, time, cost; "blocked" marks; case state; cost so far vs cap | When the case waits for approval → 5, 6 or 7 (by event type) · on stop → 11 |
| 5 | Scenario comparison | Base case first, then each scenario: EMI, months left, total interest, change, affordability; scenario bars; failed scenarios shown as failed | [Read the explanation] → 7 · approval bar (8) docked at the bottom |
| 6 | Refinance view | Verdict (Switch, Stay, Negotiate, Wait), switching cost lines, break-even month, margin check, break-even curve, "estimate, confirm with your bank" | [Read the explanation] → 7 · approval bar (8) docked · missing conversion fee → asked on the page, never defaulted |
| 7 | Explanation panel | Plain words, each number marked "✓ engine", assumptions list (floating rates stay at today's benchmark), estimate warning | [See the numbers] → 5 or 6 · approval bar (8) docked |
| 8 | Approval bar | Recommended option, other options, reason box | [Approve] (off while numbers are unverified) → saved, new baseline → 2 · [Change…] (needs an option or a reason) → saved → 2 · [Reject…] (needs a reason) → saved → 2 · after a decision: read-only record |
| 10 | Rules panel | RBI rules R1 to R8 with status and how sure we are, allowed charges for this loan, contract breaches | [Back to loan] → 2 |
| — | Cases list | Every case: event, state (new, analysing, waiting for approval, approved, changed, rejected, handed over, failed), date, decision and reason | A case → 4 (running), 5/6/7 (waiting), read-only record (decided), 11 (handed over) |
| 11 | Hand-over and errors | "I stopped and need you to take over", what stopped it, what is needed, checkpoint, steps done | [Resume from checkpoint] → 4 · [Take over] → 1 · [Give the missing value] (e.g. expected return) → resumes → 4 |
| 12 | Disclaimer and privacy | Footer on every page; full page at `/privacy` | [Read more] → `/privacy` |

### Which result page a case opens, by event

| Event | Result page after the trace |
|---|---|
| `letter_uploaded` | 9 (confirm), no approval bar |
| `rate_change` | 5 Scenario comparison |
| `income_change` | 5 Scenario comparison |
| `bonus` (prepay or invest) | 5 Scenario comparison |
| `new_offer` / switch question | 6 Refinance view |
| `borrower_question` | the page of the closest event |
| "Which loan first?" | 5 Scenario comparison (prepayment ranking) |

All of them lead to 7 (explanation) and 8 (approval), except a letter.

## Error and empty states (never a blank screen)

| Where | State | What the page shows |
|---|---|---|
| Login | Wrong password / wrong code / locked | One plain message; tries left; when the lock ends |
| Login | Half signed-in session expired | "Your login timed out. Please start again." → `/login` |
| Any app page | Not signed in | Redirect to `/login`, then back to the page asked for |
| Any app page | Account opens another borrower's loan or case | "You can't open this." → 1 |
| 1 | No loans yet | "Upload your sanction letter to begin." [Upload a letter] → 9 |
| 4 | Cost cap reached / three refusals / number check failed three times | → 11 with the reason |
| Any | Server error | Plain message and [Try again]; never a blank page |

## Routes summary

| Route | Login needed | Page |
|---|---|---|
| `/`, `/how-it-works`, `/about`, `/privacy` | No | Public pages |
| `/login`, `/signup` | No | Step 1 / create account |
| `/login/verify`, `/login/recovery` | Password step passed | Step 2 |
| `/mfa/setup`, `/mfa/recovery-codes` | Password step passed (first time) or signed in | MFA setup |
| `/app#/...`, `/upload` | Signed in (password + TOTP) | The app |
| `/api/...` (existing) | Signed in | Data for the app |
| `/api/auth/...` (new: login, verify, recovery, setup, logout) | Varies | Login steps |

## Next steps (when building starts)

1. Record the login decision (D-0xx) and update `user-flow.md` ("the borrower is the only user") and `screens.md` (borrower picker becomes demo-only).
2. Decide how a forgotten password is reset with no email on the account.
3. Add wireframes for the public pages and the six login pages to `docs/wireframes/`.
4. Build in this order: login pages and `/api/auth/...` → protect `/app`, `/upload`, `/api` → landing and public pages → the remaining screens 4 to 8, 10 to 12 (already planned in the tracker).
