# Screens

Every screen is built. The [screen flow as built](../wireframes/screen-flow.html) shows the live website; the [wireframes page](../wireframes/index.html) compares it with the original drawings of 16 December, which are kept in [`original-plan-2026-12-16/`](../wireframes/original-plan-2026-12-16/README.md). The full per-screen description, with data sources and states, is in the [wireframe source](../../Project-architechture/intermediate-wireframe-source.md). This page is the short version.

**Fixed choices:** one page served by the backend, plain JavaScript, no build step; live trace by server-sent events; every screen works with the demo reader; every number comes from the engine, never typed by an AI; never a blank error screen.

**On every screen:** top navigation (Portfolio · Loan · Rules · Events · Trace · Upload), a borrower picker, and the footer from screen 12. Money is shown as ₹ with Indian grouping (₹55,00,000), rates to two decimals, dates like "18 Feb 2027".

## The 12 screens

| # | Screen | Purpose | Key content | Status |
|---|---|---|---|---|
| 1 | Portfolio home | Pick a borrower; see loans, balances, EMI burden, warnings | Borrower picker, loans table, EMI share of income, spare money, affordability, next-reset warnings | **Built** (19 Dec) |
| 2 | Loan detail | Where one loan stands and how it runs | Rate as benchmark plus spread, EMI, balance, months left, total cost, three charts | **Built** (19 Dec) |
| 3 | Event simulator | Start a case with one click | The real benchmark changes the engine found (each with an Analyse button), income input, bonus with expected return, switch-or-stay for a loan, which loan first, letter upload | **Built** (19 Dec) |
| 4 | Live agent trace | Watch the agents work, with cost | Step, agent, tool and result, time and cost, "blocked" marker, case state, cost so far against the cap | **Built** (19 Dec) |
| 5 | Scenario comparison | "What if" options side by side | Base case first, then each scenario: EMI, months left, total interest, change, affordability | **Built** (19 Dec) |
| 6 | Refinance view | Is switching worth it? | Verdict, switching cost lines, break-even month, margin check, break-even curve, teaser tag, estimate wording | **Built** (19 Dec) |
| 7 | Explanation panel | Plain words with proof | Explanation with each number marked "✓ engine", assumptions list, estimate warning | **Built** (19 Dec) |
| 8 | Approval bar | Only the person decides | Recommended option, other options, reason box, Approve · Change… · Reject… | **Built** (19 Dec) |
| 9 | Upload a letter and confirm | The Document Reader's screen | Letter beside 16 fields, statuses, citations, Confirm, Cancel | **Built** (nine states captured) |
| 10 | Rules panel | Which RBI rule applied and how sure we are | Rules R1 to R8 with status, allowed charges for the loan, contract breaches | **Built** (19 Dec) |
| 11 | Hand-over and error states | Never a blank screen | "I stopped and need you to take over", what stopped it, what is needed, checkpoint, a form for what only the person can give, Resume; paused at the AI's daily limit | **Built** (20 Dec), part of the trace page |
| 12 | Disclaimer and privacy | A page linked from every footer | Not a bank, lender or broker; every answer is an estimate; synthetic data; what is hidden from the AI | **Built** (20 Dec) |

**Added since the plan, on the 3D website** ([its README](../../3d-website/README.md)): sign in, the home sphere, Try it, How it works, Trust, Team, and over every page the menu, the Demo tour and Ask LoanPilot.

## Screens 1 to 3 as built (19 December, decision D-050)

The website is one page served by the backend at `/`. All the screens' code, screen 9's page included, lives in one folder, `src/loanpilot/screens/` (see its README): plain JavaScript, no build step, nothing loaded from the internet, charts drawn as plain SVG at the real width of their box. The top bar (one shared piece of code, `shell.js`, used by every screen including screen 9) shows Portfolio, Loan, Events and Upload a letter, with a borrower picker; Trace and Rules appear when screens 4 and 10 exist. The footer says the data is made up, that this is not financial advice, and whether the agents run on the demo model or the live AI. Every figure is the engine's own text (₹ with Indian grouping, dates like "18 Feb 2027"); the page does no arithmetic on money.

Differences from the wireframes, all chosen on 19 December:
- **Rate buttons.** The data is frozen and already holds real benchmark changes (repo 5.25 to 5.50 on 7 Oct, 5.50 to 6.00 on 4 Dec 2026), so the simulator lists the changes that reach the chosen loan, each with an "Analyse this change" button, instead of hypothetical ±0.25 and ±0.50 buttons.
- **New offer.** The Monitor scans every current offer for a loan and gives one verdict, so the screen asks for a loan ("Check offers for this loan") instead of one offer.
- **Added to the simulator:** "Which loan should I pay down first?" (the question with topic `loan_order`, DC07) and a short "Cases you started" list. The full trace, comparison and approval are screens 4 to 8.
- **Months left** shows the engine's projected figure (171 for DC05, not 162).
- **Screen 9** moved from `/` to `/upload`, its page file moved into the `screens/` folder, and it now has the shared top bar and footer (it keeps its own title strip below the bar); the home page is now the portfolio. Run on its own (the Document Reader's small app) the page is unchanged.

## Screens 4 to 8 as built (19 December, decisions D-051 and D-052)

Each is its own page (`#/trace/<case>`, `#/scenarios/<case>`, `#/refinance/<case>`, `#/explanation/<case>`, `#/approval/<case>`), but they are one system: the same top bar (which now has a **Trace** item that opens the last case), the same case header (title, state, borrower, loan, demo-mode tag) and a sub-menu across them. A page the case has no data for is greyed out (a rate change has no switch-or-stay answer, a case that stopped early has no options). While a proposal waits, a compact bar fixed to the bottom of every case page says what is recommended and opens the Approval page, where the person approves, changes or rejects. Starting a case from the simulator opens its trace.

- **4 Trace:** live, step by step: each agent, each tool, how long it took, anything blocked, the number check, and the cost so far in rupees against the two caps (real prices, D-055; in demo mode the box says it is not real spending). A tool's name is always shown; its result only when the person asks ("Show the engine's result"), never paraphrased. If the case stopped, it shows why, the form for what only the person can give (the return they expect from investing; the lender's conversion fee) and **Resume**; a missing event detail links to the simulator.
- **5 Scenarios:** the options you can choose and the what-if changes, as tables and bars. Base case first; recommended and flagged ("stretched", "not affordable") options marked; the assumptions listed.
- **6 Refinance:** the Monitor's verdict, the evidence (switching cost lines and the engine's total, what you get back, the margin check), the teaser tag and a break-even chart.
- **7 Explanation:** the Explainer's sentences, with every figure marked as the engine's own, the estimate note, assumptions, the Planner's reasons, and how the number check went (tries, each figure and its source). If the explanation could not be written, only the engine's figures are shown.
- **8 Approval:** the recommended option and the others, Approve, Change… (choose an option, or your own plan, with a reason) and Reject… (reason needed); a refusal (for example personal data in a reason) is shown and nothing is saved. A decided case shows the decision record and its baseline.
- **Rupees only (D-051).** Every amount is in rupees. The AI's prices are converted from dollars at a fixed 90 rupees per dollar, and the caps are ₹50 a case and ₹500 a day (D-055). A live rupee-dollar rate checker is a later item.

## Screen 10 as built, and the demo cases (19 December, decision D-053)

The **rules panel** is its own page, `#/rules/<loan>`, reached from a **Rules** item in the top bar (it follows the loan you were on), a "Rules for LN…" chip in every case header, and the loan page. It shows the loan's rule category and lender layer; what the rules allow beside what the contract says (part-prepayment charge, foreclosure charge, lock-in); the rule that decided it with its verification status; the contract terms the rules do not allow (flags, not legal findings); and all of R1 to R8 with how sure we are (R8 is "secondary sources only"). It reads `GET /api/rules/{loan}`, which now also returns the contract's terms, the breaches and every rule; nothing is calculated on the page.

Two things the demo cases showed were missing, and were added to the case pages: the **Scenarios** page now shows **prepay or invest side by side** when the person gave a return (both end values, the interest saved, the charge, and the person's own return beside them), and the **Explanation** page shows the engine's **ranking of the loans** for a which-loan-first question, with its note that loans within 0.10 points are ordered with a no-charge loan first.

The eight demo cases are stored together in `demo-cases/` (see its README): one folder each with the story, the steps to click, the engine's figures, `record.json` (what the app saved) and screenshots of every screen at a laptop and a phone size.

## How the screens connect

```
Portfolio (1) ──Open──> Loan detail (2) ──simulate──> Event simulator (3)
      │                        ├──refinance──> Refinance view (6)
      │                        └──rules─────> Rules panel (10)
      └──upload letter──> Upload & confirm (9)
Event simulator (3) ──start case──> Live agent trace (4)
Trace (4) ──results──> Scenario comparison (5) · Refinance view (6) · Explanation panel (7)
Explanation panel (7) ──> Approval bar (8) ──decision──> saved as baseline
Any step may stop ──> Hand-over and error states (11) · footer on every page: (12)
```

## Sketch: screen 9, upload and confirm (built, version B "paper beside")

```
┌────────────────────────────────────┬──────────────────────────────────────────┐
│ THE LETTER (text of the PDF)       │ LOAN DETAILS (16 fields)                 │
│                                    │ Loan type       [home        ] found     │
│ ...sanctions you a Home Loan...    │   “...sanctions you a Home Loan...”      │
│ ▒▒ proof sentence highlighted ▒▒   │ Loan amount     [5500000     ] found     │
│                                    │ Part-prepayment [            ] missing   │
│                                    │   (red: fill in from your own records)   │
│                                    │ Lock-in         [12          ] uncertain │
│                                    │   reason shown · [I checked it]          │
│                                    │ [Check again]  [Confirm — off] [Cancel]  │
└────────────────────────────────────┴──────────────────────────────────────────┘
 Footer: name, PAN and account numbers are hidden before any AI reads the letter · demo reader
```

The 16 fields, in order: loan type, purpose, lender, sanction date, first EMI date, loan amount, tenure (months), moratorium (months), rate type, benchmark, spread or fixed rate, rate reset (months), processing fee, part-prepayment charge, foreclosure charge, lock-in (months).

Statuses and colours: **found** (plain), **uncertain** (amber, with the reason and an "I checked it" control), **missing** (red, an empty box to fill in). After the person acts: "entered by you" or "checked by you". "Carry on anyway" is always answered with a refusal and the reason.

States captured as screenshots in `Agents/document-reader/screenshots/`: 01 start; 02 clean letter ready; 03 missing field blocks Confirm; 04 "continue anyway" refused; 05 settled; 06 confirmed; 07 uncertain fields; 08 hidden instruction stopped; 09 two loans in one letter (hand-over).

## Sketch: screen 11, hand-over

```
┌─ I stopped and need you to take over. ───────────────────────────┐
│ What stopped me:  <plain reason>                                 │
│ What I need:      <what the person must give or decide>          │
│ Checkpoint saved: <id> · Done so far: Monitor ✓ Scenario ✓ ...   │
│ [Resume from checkpoint]   [Take over]                           │
└──────────────────────────────────────────────────────────────────┘
```

## Charts (data built by `engine/chartdata.py`)

| Chart | Screen | What it plots |
|---|---|---|
| Balance over time | 2 | Balance after every EMI; past solid, future dashed; marks part-prepayments |
| Interest against principal | 2 | Each month's interest, principal and prepayment, with running totals |
| EMI against tenure | 2 | EMI and total interest for each tenure, never past the legal maximum |
| Break-even curve | 6 | Running saving against the switching cost, break-even month marked |
| Scenario bars | 5 | Total interest and months left per scenario, base case first |

## Screen rules that follow from the code

- **Approve** is disabled while numbers are unverified; Reject stays available. **Change** needs a shown option or a reason; **Reject** needs a reason.
- A missing person-only value (the lender's conversion fee, the expected investment return) is always asked for on screen, never defaulted.
- A scenario that failed is shown as failed, never hidden.
- The switch answer is shown as an estimate to confirm with the bank.
- Floating-rate results show the assumption "Floating rates stay at today's benchmark for the rest of the loan."

## Screens 11 and 12 as built (20 December, decision D-056)

- **11 Hand-over and error states** stay on the trace page (why the case stopped, a form for what only the person can give, **Resume**); a page that fails says so plainly and offers to try again. No page of its own.
- **12 Disclaimer and privacy** is its own page, `#/about`, linked from the footer of every screen (screen 9 included when served at `/upload`). It says (the words "educational project, not financial advice" were removed on 22 December, D-071): not a bank, lender or broker; every answer is an estimate to confirm with the bank; nothing can move money, apply for or switch a loan; every figure comes from the engine; floating rates stay at today's benchmark; R1 to R7 checked against RBI sources, R8 on secondary sources only; the data is made up (dataset version and as-of date from `/api/health`); what is hidden before any text reaches the AI or a log; the mode; where cases and uploads are kept.
- The **Refinance view** now says "An estimate: confirm with your bank before you act." right under the verdict, as well as the full note at the bottom.
