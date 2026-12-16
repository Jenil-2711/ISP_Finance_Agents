# Screens

Twelve screens, drawn as low-fidelity wireframes in [`docs/wireframes/index.html`](../wireframes/index.html) (a picture is in `docs/wireframes/wireframes.png`) and as a flow in `docs/wireframes/screen-flow.html`. The full per-screen description, with data sources and states, is in the [wireframe source](../../Project-architechture/intermediate-wireframe-source.md). This page is the short version.

**Fixed choices:** one page served by the backend, plain JavaScript, no build step; live trace by server-sent events; every screen works with the demo reader; every number comes from the engine, never typed by an AI; never a blank error screen.

**On every screen:** top navigation (Portfolio · Loan · Events · Trace · Rules), a borrower picker, and the footer from screen 12. Money is shown as ₹ with Indian grouping (₹55,00,000), rates to two decimals, dates like "18 Feb 2027".

## The 12 screens

| # | Screen | Purpose | Key content | Status |
|---|---|---|---|---|
| 1 | Portfolio home | Pick a borrower; see loans, balances, EMI burden, warnings | Borrower picker, loans table, EMI share of income, spare money, affordability, next-reset warnings | To build |
| 2 | Loan detail | Where one loan stands and how it runs | Rate as benchmark plus spread, EMI, balance, months left, total cost, three charts | To build |
| 3 | Event simulator | Start a case with one click | Repo rate buttons (±0.25, ±0.50), income input, bonus with expected return, new offer picker, letter upload | To build |
| 4 | Live agent trace | Watch the agents work, with cost | Step, agent, tool and result, time and cost, "blocked" marker, case state, cost so far against the cap | To build |
| 5 | Scenario comparison | "What if" options side by side | Base case first, then each scenario: EMI, months left, total interest, change, affordability | To build |
| 6 | Refinance view | Is switching worth it? | Verdict, switching cost lines, break-even month, margin check, break-even curve, teaser tag, estimate wording | To build |
| 7 | Explanation panel | Plain words with proof | Explanation with each number marked "✓ engine", assumptions list, estimate warning | To build |
| 8 | Approval bar | Only the person decides | Recommended option, other options, reason box, Approve · Change… · Reject… | To build |
| 9 | Upload a letter and confirm | The Document Reader's screen | Letter beside 16 fields, statuses, citations, Confirm, Cancel | **Built** (nine states captured) |
| 10 | Rules panel | Which RBI rule applied and how sure we are | Rules R1 to R8 with status, allowed charges for the loan, contract breaches | To build |
| 11 | Hand-over and error states | Never a blank screen | "I stopped and need you to take over", what stopped it, what is needed, checkpoint, Resume or Take over | Document Reader part built |
| 12 | Disclaimer and privacy note | Footer on every page | Educational, not financial advice, all data made up, personal data hidden, mode (demo reader or live AI) | To build |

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
