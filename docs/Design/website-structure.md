# Website structure

**Structure only. Nothing on this page is built yet** except where a row says "Built". It describes which pages the LoanPilot website has, what is on each one, and where every button goes. The detailed design of screens 1 to 12 stays in [screens.md](screens.md) and [user-flow.md](user-flow.md); this page puts them into one site that **starts at the login page**, uses **email login with email OTP and TOTP MFA** (and a recovery email), and lets the person choose **when they are logged out automatically**.

Written 19 Dec 2026. Changed the same day: the login page is now the first page, and nothing about LoanPilot is shown before a successful login. Changed again: people sign in with their **email**, can add a **recovery email**, and **email OTP + TOTP** codes protect creating an account, signing in and resetting a forgotten password.

## What the website is for (project summary)

LoanPilot is an AI agent that **plans a loan, re-plans it when life changes, and says whether switching lenders really saves money**. The borrower uploads a sanction letter, confirms its 16 details, then sees events (rate change, income change, bonus, new offer, a question) analysed by five agents: Document Reader, Refinance Monitor, Scenario, Planner, Explainer. Every number comes from the tested engine, never from the AI. The person approves, changes or rejects every decision. Principle: **the AI reasons, code enforces, humans decide.** All data is made up (dataset v1).

## The three rules of this structure

1. **Login first.** Whenever the website or app opens, the first page is the login page. There is no public landing page. A person who is not signed in sees only the login page, whatever address they open.
2. **Nothing before login.** Before a successful login (password and TOTP code), the website shows nothing about LoanPilot: no description, no agents, no loans, no data, no menu. The login page shows only the name "LoanPilot" and the login form.
3. **The person chooses when they are logged out.** After they have an account and are signed in, they pick one of three auto log-out options (see "Auto log-out" below).

## Decisions to note

- **Login is new.** Until now the design has no login: the borrower is the only user, and the top bar has a **borrower picker** for the demo (screens.md, "On every screen"). With login, an account is linked to **one borrower ID** and sees only that borrower. The borrower picker stays only in **demo mode** (for the Expo, so the 8 demo cases can be shown).
- **The disclaimer footer moves behind login.** screens.md puts the footer (screen 12: not financial advice, data made up, personal data hidden, demo model or live AI) on every page. Rule 2 says nothing about the website shows before login, so the login page has no footer; the disclaimer is shown on the first page after login and in the footer of every signed-in page.
- **The account now stores email addresses. This goes against an earlier privacy choice.** Until now borrowers are identified by ID only and the account held no email. With email login, the account holds a **sign-in email** (required, verified), a **recovery email** (optional, verified, different from the sign-in email), a password hash, a TOTP secret, the borrower ID and the auto log-out choice. Still no phone number (TOTP and email OTP need no SMS). The emails are **account data, not loan data**: they are never put into the loan dataset, never shown to an agent, and never sent to the AI. The privacy page and the decision record must say this.
- **Sending email needs a mail service.** The server sends OTP codes by email, so it needs a mail provider (SMTP host and a key, kept in `.env`, never in the code). For the Expo with no network, a **demo mail mode** writes each code to the server's console instead of sending it; the login page never shows the code.
- None of this goes against ADR 0001 or `docs/adr/`. It should be recorded as a new decision (D-0xx) before it is built.

## Site map

```
NOT SIGNED IN — only the login pages exist
└── /                       Login page (the first page), two tabs:
      ├── [Sign in]          email + password
      │     ├── /login/verify      second step: TOTP code (or a code sent by email)
      │     ├── /login/recovery    use a recovery code instead
      │     └── /forgot-password   Forgot password?
      │           ├── /forgot-password/email-code  code sent to sign-in or recovery email
      │           ├── /forgot-password/totp        TOTP code (or recovery code)
      │           └── /forgot-password/new         set a new password
      └── [Create account]   first-time customers: email, recovery email (optional), password
            ├── /verify-email       code sent to the sign-in email
            ├── /verify-recovery-email  code sent to the recovery email (if given)
            ├── /mfa/setup          set up the authenticator app (QR code)
            ├── /mfa/recovery-codes save recovery codes
            └── /setup/logout       choose the auto log-out option

  Any other address while not signed in → back to / (Login page)

SIGNED IN (password + TOTP passed) — everything else
├── /app#/welcome          First page after login: disclaimer and short "how it works"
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
├── /app#/how-it-works     How LoanPilot works
├── /app#/about            About the project and the team
├── /app#/privacy          12 Disclaimer and privacy (full page)
└── /app#/account          Account and security: auto log-out, TOTP, recovery codes, log out

On every signed-in page: footer = screen 12
```

Today the built app lives at `/` (portfolio) with no login. In this structure `/` becomes the login page, the app moves to `/app`, and `/app`, `/upload` and every `/api/...` route need a signed-in session.

## Navigation map (where each button goes)

```
 Website or app opens
          │
          ▼
 ┌──────────── Login page (/) ─────────────┐
 │   [ Sign in ]   |   [ Create account ]  │   ← two tabs
 └──────┬───────────────────────┬──────────┘
        │ Sign in               │ Create account (first time)
        │ (email + password)    │ (email, recovery email, password)
        │  └─ Forgot password? ─> email code ─> TOTP code ─> new password ─> back to Sign in
        ▼                       ▼
  /login/verify           /verify-email  (6-digit code from email)
   TOTP code, or               │
   "send a code to my email"  /verify-recovery-email  (if a recovery email was given)
        │  └─ Lost device? ─> /login/recovery
        │                 /mfa/setup  (scan QR, type first TOTP code)
        │                       │
        │                 /mfa/recovery-codes
        │                       │
        │                 /setup/logout  (choose: immediately · 1 minute · 5 minutes)
        │                       │
        └──────────┬────────────┘
                   ▼
        Welcome (disclaimer, first page after login)
                   │ [Continue]
                   ▼
            Portfolio home (1)
                   │
   ┌───────────────┼───────────────────┬─────────────────┐
   ▼               ▼                   ▼                 ▼
 Loan detail (2)  Event simulator (3)  Upload letter (9)  Cases list
  │ [Simulate]──>(3)   │ [Analyse]       │ [Confirm]──> Loan detail (2)
  │ [Switching?]──>(4) │ [Check offers]  │ [Cancel] ──> Portfolio (1)
  │ [Rules]──>(10)     │ [Prepay/invest] │ hand-over ──> (11)
                       │ [Which first]
                       ▼
              Live agent trace (4)
                       │ (case reaches waiting_for_approval)
        ┌──────────────┼───────────────┐
        ▼              ▼               ▼
  Scenario (5)   Refinance (6)   Explanation (7)
        └──────────────┼───────────────┘
                       ▼
               Approval bar (8)
   [Approve] [Change…] [Reject…] ──> decision saved ──> Loan detail (2)

 Any step that stops ──> Hand-over (11): [Resume]──>(4)  [Take over]──>(1)

 From any signed-in page:
   [Account ▾] → Account and security · Log out
   Auto log-out fires (the person's chosen option) → Login page (/)
   [Log out] → Login page (/)
```

## The login page `/` (the first page)

The only thing a person sees before signing in. Two tabs at the top: **Sign in** (selected by default) and **Create account**.

### Tab 1: Sign in

```
┌──────────────────────── LoanPilot ───────────────────────┐
│                                                          │
│      ┌─────────────┬──────────────────┐                  │
│      │  Sign in ●  │  Create account  │                  │
│      └─────────────┴──────────────────┘                  │
│                                                          │
│      Email      [                          ]             │
│      Password   [                          ] [show]      │
│                                    Forgot password?      │
│      [ Sign in ]                                         │
│                                                          │
│      New here? Create an account                         │
│                                                          │
└──────────────────────────────────────────────────────────┘
   (no menu, no description, no footer, no data)
```
- [Sign in] → `/login/verify` (the second step).
- "Forgot password?" → `/forgot-password`.
- "New here? Create an account" → switches to the Create account tab.
- Wrong email or password: one message, "Email or password is wrong" (it never says which one, and never says whether the email has an account).
- An account whose sign-in email is not verified yet: after the password, it goes to `/verify-email` first.

### Tab 2: Create account (first-time customers)

```
┌──────────────────────── LoanPilot ───────────────────────┐
│      ┌─────────────┬──────────────────┐                  │
│      │   Sign in   │ Create account ● │                  │
│      └─────────────┴──────────────────┘                  │
│                                                          │
│      Email                [                     ]        │
│      Recovery email       [                ] (optional)  │
│        a second address, used if you lose the first      │
│      Password             [                     ]        │
│      Password again       [                     ]        │
│      Borrower ID          [                     ] (demo) │
│                                                          │
│      [ Create account ]                                  │
│                                                          │
│      Already have an account? Sign in                    │
└──────────────────────────────────────────────────────────┘
```
- [Create account] → `/verify-email` (a 6-digit code is sent to the email). The account cannot be used until the email is verified, TOTP is set up and the auto log-out option is chosen.
- "Already have an account? Sign in" → switches to the Sign in tab.
- Passwords do not match, password too short, email not valid, recovery email the same as the email: one plain message under the box, nothing else on the page changes.
- Email already used: the page still goes to `/verify-email` and says "If this email can be used, we sent a code". The email's owner gets a note that someone tried to create an account. (So the page never reveals which emails have accounts.)
- Borrower ID: for the demo, the made-up borrower the account is for. For the Expo the team may create the accounts instead.

## Login with email, email OTP and TOTP

Two kinds of 6-digit codes are used. They are different things:

| Code | Where it comes from | Used for |
|---|---|---|
| **Email OTP** | Sent by LoanPilot to the person's email; one use; valid 10 minutes | Proving they own the email: creating an account, verifying a recovery email, forgotten password, and as a backup second step at sign-in |
| **TOTP** | Made by an authenticator app (Google Authenticator, Microsoft Authenticator, Authy, 1Password and similar) from a secret shared once through a QR code; changes every 30 seconds | The main second step at every sign-in, and the second check when resetting a password |

Every way in needs **two things**: the password plus a code, or (for a forgotten password) two separate codes. MFA is **required**: there is no way into the website with only a password.

| Journey | Step 1 | Step 2 | Step 3 |
|---|---|---|---|
| Create account | Email, password (+ recovery email) | **Email OTP** to the email (and to the recovery email, if given) | Set up **TOTP** (scan QR, type first code) |
| Sign in | Email + password | **TOTP** code (default) — or **email OTP** if the app is not at hand — or a recovery code | — |
| Forgot password | Email | **Email OTP** to the sign-in email or the recovery email | **TOTP** code (or a recovery code), then a new password |

### Flow

```mermaid
flowchart TD
  O([Website or app opens]) --> A
  A[/"/ Login page: Sign in tab (email + password)"/] -->|wrong| A
  A -->|right| B[/login/verify: TOTP code/]
  B -->|"Use a code sent to my email"| BE[/login/verify: email OTP/]
  BE -->|code ok| W
  A -->|Forgot password?| F1[/forgot-password: enter email/]
  F1 --> F2[/forgot-password/email-code: email OTP/]
  F2 -->|"No access to that email?"| F2R[Send to recovery email instead]
  F2R --> F2
  F2 -->|code ok| F3[/forgot-password/totp: TOTP or recovery code/]
  F3 -->|ok| F4[/forgot-password/new: new password/]
  F4 --> A
  A -->|Create account tab| U[/"/ Login page: Create account tab"/]
  B -->|code ok| W[Welcome, then Portfolio home]
  B -->|wrong code| B
  B -->|5 wrong tries| L[Locked for 15 minutes]
  B -->|Lost your device?| R[/login/recovery/]
  R -->|recovery code ok, code is used up| W
  U --> V[/verify-email: email OTP/]
  V -->|recovery email given| VR[/verify-recovery-email: email OTP/]
  V -->|no recovery email| S
  VR --> S[/mfa/setup: scan QR, type first TOTP code/]
  S -->|first code ok| C[/mfa/recovery-codes/]
  C -->|I saved them| T[/setup/logout: choose auto log-out/]
  T --> W
  W -.->|auto log-out or Log out| A
```

### `/verify-email` — confirm the sign-in email (after Create account)

```
┌─────────────── Check your email ────────────────────┐
│ We sent a 6-digit code to  j•••@example.com         │
│        [ _ ][ _ ][ _ ]  [ _ ][ _ ][ _ ]             │
│ [Verify email]                                      │
│ Didn't get it? [Resend code] (in 60 s)              │
│ Wrong address? [Change email] → Create account tab  │
└─────────────────────────────────────────────────────┘
```
- Code ok → `/verify-recovery-email` if a recovery email was given, otherwise `/mfa/setup`.
- The address is shown partly hidden (`j•••@example.com`).

### `/verify-recovery-email` — confirm the recovery email

The same page, for the recovery email. [Verify] → `/mfa/setup`. [Skip for now] → `/mfa/setup` (the recovery email is then removed and can be added later in Account). An unverified recovery email is never used.

### `/login/verify` — the second step at sign-in

```
┌──────────── Enter the code from your app ───────────┐
│ Open your authenticator app and type the 6-digit    │
│ code for LoanPilot.                                 │
│        [ _ ][ _ ][ _ ]  [ _ ][ _ ][ _ ]             │
│ [Verify]                                            │
│ Don't have your app? Send a code to my email        │
│ Lost your device? Use a recovery code               │
│ [Back to sign in]                                   │
└─────────────────────────────────────────────────────┘
```
- **TOTP is the default.** [Verify] → Welcome → Portfolio home. Wrong code: "That code didn't work. Check your app and try again." with tries left.
- **"Send a code to my email"** switches the same page to an email OTP: "We sent a code to j•••@example.com" with the same six boxes, [Verify] and [Resend code]. Code ok → Welcome. The person gets an email afterwards: "You signed in with an email code instead of your app."
- Reachable only right after a correct password (a short-lived "half signed-in" state). It expires after 5 minutes → back to `/`.
- No "trust this browser" option: with the auto log-out rule, every sign-in asks for a code.

### `/login/recovery` — recovery code

One box for a recovery code (e.g. `ABCD-EFGH`). [Use code] → Welcome, with a banner "You used a recovery code. N left. Set up your authenticator again in Account." Each code works once.

### Forgot password (OTP + TOTP)

Four short pages. The password can be reset only with **an email OTP and a TOTP code** (or a recovery code instead of the TOTP code), so someone who gets into the person's email alone cannot take the account.

**1. `/forgot-password` — which account**
```
┌──────────────── Forgot your password? ──────────────┐
│ Email   [                          ]                │
│ [Send code]                                         │
│ [Back to sign in]                                   │
└─────────────────────────────────────────────────────┘
```
[Send code] → step 2. The page always says "If this email has an account, we sent a code to it", whether or not it has one.

**2. `/forgot-password/email-code` — email OTP**
```
┌──────────────── Check your email ───────────────────┐
│ We sent a 6-digit code to  j•••@example.com         │
│        [ _ ][ _ ][ _ ]  [ _ ][ _ ][ _ ]             │
│ [Continue]           [Resend code] (in 60 s)        │
│ Can't open that email? Send the code to my          │
│ recovery email (r•••@example.org) instead           │
└─────────────────────────────────────────────────────┘
```
- Code ok → step 3.
- "Send to my recovery email" appears only if the account has a verified recovery email.

**3. `/forgot-password/totp` — TOTP code**
```
┌──────────── One more check ─────────────────────────┐
│ Type the 6-digit code from your authenticator app.  │
│        [ _ ][ _ ][ _ ]  [ _ ][ _ ][ _ ]             │
│ [Continue]                                          │
│ Lost your device? Use a recovery code               │
└─────────────────────────────────────────────────────┘
```
- Code ok → step 4. "Use a recovery code" swaps the boxes for one recovery-code box.
- **Lost both the device and the recovery codes:** the password cannot be reset here. The page says "Ask the LoanPilot team to reset your account", and an admin does it (decide who before building).

**4. `/forgot-password/new` — new password**
New password, new password again, [Save new password] → back to `/` (Sign in tab) with "Your password was changed. Please sign in." Every open session of the account is ended, and an email is sent to the sign-in email and the recovery email: "Your password was changed."

### Recovery email

- **What it is:** a second email address, different from the sign-in email, used only for account recovery and security notices. It is never used to sign in.
- **Added:** on the Create account tab (optional) or later in Account and security. It is used only after it is verified with an email OTP sent to it.
- **Used for:** the forgot-password code when the person cannot open their sign-in email; copies of security notices (password changed, sign-in with an email code, new authenticator, emails changed).
- **Changed or removed:** in Account, after a **TOTP code** (or a recovery code). The new address gets an email OTP; the old address gets a notice.
- **Changing the sign-in email** works the same way: TOTP code, then an email OTP to the new address; the old address gets a notice.

### `/mfa/setup` — set up the authenticator (after the email is verified)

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
- The QR code holds an `otpauth://totp/LoanPilot:<email>?secret=...&issuer=LoanPilot` link, drawn on the page itself (the screens load nothing from the internet).
- MFA is switched on only after the first code is right → `/mfa/recovery-codes`.

### `/mfa/recovery-codes` — save recovery codes

Ten one-time codes, shown once, with [Download as text] and [Copy]. [I saved them] (needs a tick box "I have saved these codes") → `/setup/logout`.

## Auto log-out (chosen by the person)

The person decides when LoanPilot logs them out. There are exactly **three options**:

| Option | What happens |
|---|---|
| **Log out immediately** | Logged out as soon as they leave LoanPilot: close the tab, the browser or the app, or switch away from it. Next time it opens, the login page asks again. |
| **After 1 minute** | Logged out after 1 minute with no activity (no click, no typing, no scrolling). |
| **After 5 minutes** | Logged out after 5 minutes with no activity. |

Where it is set:

1. **The first time**, on `/setup/logout`, right after creating the account (before entering the website). The person must pick one; it cannot be skipped. "After 5 minutes" is pre-selected.
2. **Any time later**, in Account and security (`/app#/account`). The change applies at once.

```
┌──────────── When should we log you out? ────────────┐
│ ( ) Log out immediately — when I leave LoanPilot    │
│ ( ) After 1 minute without activity                 │
│ (●) After 5 minutes without activity                │
│                                                     │
│ You can change this any time in Account.            │
│ [Save and continue]                                 │
└─────────────────────────────────────────────────────┘
```

Behaviour:
- **Warning before a timed log-out.** For 1 minute and 5 minutes, a small notice appears 15 seconds before: "You'll be logged out in 15 s. [Stay signed in]". Clicking it counts as activity.
- **What "activity" means:** a click, a key press, scrolling or touching the page in LoanPilot. A case running in the background (the live trace) does **not** keep the person signed in.
- **After log-out:** the page goes straight to the login page `/`, and nothing from the website stays on screen. The "Back" button does not show the old pages.
- **A running case is not lost.** Cases are saved with checkpoints already (case state machine); after signing in again, the Cases list shows it where it was. An approval is never made by the log-out.
- **Unsaved input** (e.g. half-typed fields on the confirm screen, a reason in the approval box) is lost on log-out; the page says so in the warning notice.
- **Enforced by the server, not only the page.** The server stores the choice and ends the session itself: "immediately" uses a session that ends when the tab or app closes plus a very short server timeout; 1 and 5 minutes use an inactivity timeout of that length. A page left open cannot keep a session alive past the chosen time.

## Signed-in website

### Welcome `/app#/welcome` (first page after every login)

The first time anything about LoanPilot is shown. Short and the same every time:
- The disclaimer (screen 12): educational, not financial advice · all data made up · personal data hidden before any AI reads a letter · nothing is sent to any bank · demo model or live AI.
- One line of what LoanPilot does and the principle: The AI reasons · Code enforces · You decide.
- Your auto log-out setting: "You will be logged out after 5 minutes without activity. [Change]" → Account.
- [Continue] → Portfolio home (1).

### The shared frame (every signed-in page)

```
┌──────────────────────────────────────────────────────────────────────────┐
│ LoanPilot  Portfolio · Loan · Events · Upload a letter · Cases · Rules   │
│                         [Borrower ▾ demo only]  [Help ▾]  [Account ▾]    │
├──────────────────────────────────────────────────────────────────────────┤
│                              PAGE CONTENT                                │
├──────────────────────────────────────────────────────────────────────────┤
│ Not financial advice · All data made up · Personal data hidden · Demo AI │
│ Auto log-out: after 5 minutes                                            │
└──────────────────────────────────────────────────────────────────────────┘
```
- Help menu: How it works · About · Privacy.
- Account menu: Account and security · Log out.
- Today's top bar is `shell.js`; Cases, Rules, Help, Account and the auto log-out line are the additions. Trace has no tab of its own: you reach it from a case.

### Page by page

| # | Page | What is on it | Buttons and where they go |
|---|---|---|---|
| — | Welcome | Disclaimer, one-line summary, auto log-out setting | [Continue] → 1 · [Change] → Account |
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
| — | How it works | The flow (enter loan → compare → pick → monitor → alert), the five agents, "every number from tested code", "only you decide", hand-over | [Back] → previous page |
| — | About | The course (Reimagining Finance with Agentic AI, Ahmedabad University), the team, Expo 24 Dec 2026, the made-up dataset, the only real data (RBI repo rate history) | [Back] → previous page |
| 12 | Disclaimer and privacy | Footer on every signed-in page; full page with what the account stores (sign-in email, recovery email, password hash, TOTP secret, borrower ID, auto log-out choice) and that emails never reach the AI or the loan data | [Back] → previous page |
| — | Account and security | Sign-in email, **recovery email** (verified or not, [Add] / [Change] / [Remove]), borrower ID, **auto log-out (3 options)**, [Change password] (current password + TOTP code), two-step login on, [Set up a new authenticator] (asks a current code) → `/mfa/setup`, [Make new recovery codes] (asks a code) → `/mfa/recovery-codes` | [Save] stays · changing an email → TOTP code, then an email OTP to the new address · [Log out] → `/` |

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
| Login page | Wrong password / wrong code / locked | One plain message; tries left; when the lock ends. Nothing else about LoanPilot |
| Login | Half signed-in session expired | "Your sign-in timed out. Please start again." → `/` |
| Email OTP | Wrong code / code older than 10 minutes / already used | "That code didn't work or has expired." [Resend code] |
| Email OTP | Too many codes asked for | "Too many codes. Try again in N minutes." |
| Email OTP | Mail service down | "We couldn't send the email right now. Try again, or use your authenticator app." Never a blank page |
| Forgot password | No device and no recovery codes | "Ask the LoanPilot team to reset your account." |
| Any address | Not signed in | The login page `/`; after sign-in, the person goes to Welcome, then to the page they asked for |
| Any signed-in page | Auto log-out fired | Login page `/` with "You were logged out (your setting: after 1 minute)." |
| Any signed-in page | Account opens another borrower's loan or case | "You can't open this." → 1 |
| 1 | No loans yet | "Upload your sanction letter to begin." [Upload a letter] → 9 |
| 4 | Cost cap reached / three refusals / number check failed three times | → 11 with the reason |
| Any | Server error | Plain message and [Try again]; never a blank page. Before login, the message says nothing about the website |

## Rules for the login (to check when it is built)

- Passwords stored only as a slow hash; the TOTP secret stored encrypted, never shown again after setup, never logged, never sent to the AI.
- TOTP codes: 6 digits, 30-second step, one step either side allowed for clock drift; the same code is not accepted twice.
- Email OTP codes: 6 digits, random, valid 10 minutes, one use, stored only as a hash; a new code cancels the old one; resend after 60 seconds; at most 5 codes per email per hour; 5 wrong tries cancel the code.
- Pages never reveal whether an email has an account (sign in, create account and forgot password all give the same answer).
- Emails are hidden on screen (`j•••@example.com`), never logged in full, never shown to an agent or sent to the AI, and never stored with the loan data.
- A password reset needs an email OTP **and** a TOTP or recovery code; it ends every open session. Every security change (password, emails, authenticator, sign-in with an email code) sends a notice to the sign-in email and the recovery email.
- Mail-service settings and keys live in `.env` only; demo mail mode writes codes to the server console, never to the page.
- 5 wrong codes lock the account for 15 minutes; wrong passwords are rate-limited too.
- Session cookie: HttpOnly, Secure, SameSite. The session's life follows the person's auto log-out choice and is enforced by the server.
- Every address except the login pages, and every `/api/...` route except `/api/auth/...`, refuses a request with no signed-in session. Before login the server sends nothing about LoanPilot: no app scripts, no styles of the app, no data.
- An account sees only its own borrower's loans and cases.
- The login pages follow the screens' rules: plain JavaScript, no build step, nothing loaded from the internet, never a blank error screen.

## Routes summary

| Route | Login needed | Page |
|---|---|---|
| `/` | No | Login page: Sign in (email + password) and Create account tabs (the first page) |
| `/login/verify`, `/login/recovery` | Password step passed | TOTP code, email OTP or recovery code |
| `/forgot-password`, `/forgot-password/email-code`, `/forgot-password/totp`, `/forgot-password/new` | No (each step needs the one before) | Forgotten password: email OTP, then TOTP, then new password |
| `/verify-email`, `/verify-recovery-email` | Account just created, or signed in (changing an email) | Email OTP to confirm an address |
| `/mfa/setup`, `/mfa/recovery-codes`, `/setup/logout` | Email verified, or signed in | First-time setup |
| `/app#/...`, `/upload` | Signed in (password + TOTP) | The website |
| `/api/...` (existing) | Signed in | Data for the website |
| `/api/auth/...` (new: sign in, verify TOTP, send and check email OTP, recovery code, create account, verify email, recovery email, forgot password, set up TOTP, auto log-out setting, log out) | Varies | Login steps and the settings |
| any other address | — | Not signed in → `/` |

## Next steps (when building starts)

1. Record the login decision (D-0xx): login first, nothing shown before login, the footer moves behind login, three auto log-out options, email login with a recovery email (and why storing emails is acceptable next to the "borrowers by ID only" rule), email OTP + TOTP for sign-in, sign-up and forgotten password. Update `user-flow.md` ("the borrower is the only user") and `screens.md` (borrower picker becomes demo-only; footer on signed-in pages only).
2. Choose the mail service for email OTP (and its host for the network allowlist) and who on the team can do an admin reset when someone has lost both their device and their recovery codes.
3. Add wireframes for the login page (both tabs), the email OTP pages, the TOTP pages, the four forgot-password pages, the auto log-out page and Welcome to `docs/wireframes/`.
4. Build in this order: login page and `/api/auth/...` (email OTP with demo mail mode first) → protect `/app`, `/upload`, `/api` → auto log-out (server timeout and page notice) → Welcome, Help pages, Account → the remaining screens 4 to 8, 10 to 12 (already planned in the tracker).
