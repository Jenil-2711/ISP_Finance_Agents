# LoanPilot: the complete product description for designing wireframes

One file that holds everything the repository says about what LoanPilot is, who uses it, what each agent does, what every screen must show, where each piece of data comes from, and what state it is in. It is written so that a designer can draw every screen and every state from this file alone.

Sources (all in the repository): [problem-statement.md](../docs/problem-statement.md), [architecture.md](../docs/architecture.md), [plan.md](../docs/plan.md), [progress-tracker.md](../docs/progress-tracker.md), [assumptions-and-rules.md](../docs/assumptions-and-rules.md), [data-dictionary.md](../docs/data-dictionary.md), [demo-cases.md](../docs/demo-cases.md), [GLOSSARY.md](../GLOSSARY.md), the role cards in `Agents/*/role-card.md`, the Document Reader spec, `skills/README.md`, and the existing low-fidelity wireframes in [wireframes/index.html](../docs/wireframes/index.html). Written on Wed 16 Dec 2026 as the plan for the screens; the status marks were updated on 23 Dec 2026, when every screen was built.

**Where the website differs from this plan:** the table in [wireframes/index.html](../docs/wireframes/index.html), the [screen flow as built](../docs/wireframes/screen-flow.html), and section 18 below. The drawings of 16 December are kept in [original-plan-2026-12-16/](../docs/wireframes/original-plan-2026-12-16/README.md).

How to read the marks: **[built]** exists and is tested; **[to build]** is planned and not started (nothing is left with this mark); **[from wireframes]** comes from the existing 12 low-fidelity wireframes; **[proposed]** is a gap this file fills with a sensible choice that has not been decided yet.

---

## 1. The product on one page

**LoanPilot** is an AI agent system that helps a borrower in India (1) understand a loan, (2) re-plan it when life changes, and (3) find out whether switching lenders really saves money after all costs.

**Governing principle (shown to the person in the footer, and the rule behind every screen): the AI reasons, code enforces, humans decide.**

| Part | Does | Never does |
|---|---|---|
| Agents (AI) | Read papers, notice events, choose which calculation to run, compare results, explain | Arithmetic, applying a rule, or the final decision |
| Calculation engine and rules (code) | Every number and every rule check | Guess, or use an unstated assumption |
| Guards (code) | Hide personal data, screen documents for hidden instructions, check every number in an explanation, cap the cost | Trust an agent |
| Cases (code) | Hold the state of one event, enforce who may do what | Let an agent approve |
| The person | Confirms details; approves, changes or rejects | Nothing happens without them |

**The four problems it solves** (from the problem statement): choosing a loan (cheapest over the whole loan, not lowest EMI), choosing a tenure (EMI against total interest), re-planning when life changes (rate reset, income change, bonus: change EMI, change tenure, prepay or invest), and switching lenders (is it worth it, and from which month).

**Who it is for:** individual borrowers in India with a home, car, education or personal loan (or comparing offers), and small-business owners with a business term loan.

**Out of scope (never design screens for these):** applying for, approving or moving any loan; live bank rates (the rates are a synthetic table on the real RBI repo history); personalised financial, tax or legal advice; real customer data (all data is synthetic); handwritten letters (scanned and photographed letters are read by OCR since 20 Dec, D-060); tax benefits on interest; several papers at once; notifications.

**Mode the product runs in (shown on screen 12 and in the footer):** "demo reader" (a scripted reader, used while the live AI is not connected) or "live AI". The person is always told which.

---

## 2. The person using it

There is one kind of user in version 1: **the borrower**, who is the decision-maker. The Expo audience watches the same screens.

| Need | How the product serves it |
|---|---|
| Plain words, no finance jargon | The Explainer writes in everyday language; jargon is avoided in the glossary terms below |
| Trust in the numbers | Every number is tagged "verified by the engine"; assumptions are always listed next to results |
| Control | Only the person approves, changes or rejects; nothing is sent to any bank; a rejection or change needs a reason |
| Privacy | Name, PAN and account numbers are hidden before any AI reads the papers |
| Never a dead end | Every failure ends in a visible hand-over screen with a saved checkpoint, never a blank page |

---

## 3. The five agents (what each does, so each can be shown on the live trace)

An agent never sees raw data tables, only what its tools return. Each has a role card in `Agents/<agent>/role-card.md`.

| # | Agent | Status | Input | Tools it may use | Output (what the person sees) | Ends with |
|---|---|---|---|---|---|---|
| 1 | **Document Reader** | [built] (scripted demo reader; live AI not yet measured) | One sanction letter: a PDF, photos of its pages (up to 5) or a scanned PDF; scans read by OCR on this computer (D-060) | `record_loan_details` | 16 loan details, each with its value, the exact sentence it came from (citation) and a status: found, uncertain (with reason) or missing | The borrower's confirmation (screen 9) |
| 2 | **Refinance Monitor** | [built] | An event (rate change, income change, bonus, new offer) or a borrower request, with borrower and loan IDs | `detect_benchmark_changes`, `get_next_reset`, `detect_life_events`, `get_loan_overview`, `get_borrower_overview`, `check_rules`, `scan_better_offers`, `compare_loan_offers`, `check_same_lender_repricing`, `should_raise_refinance_alert` | A short "what changed" note, the loans affected, candidate switches with break-even and margin result. For a refinance question, one verdict: **Switch, Stay, Negotiate or Wait**, with the engine's reasons | Hands the event to Scenario or Planner |
| 3 | **Scenario** | [built] | The event and the loan or borrower IDs | `run_standard_scenarios`, `replan_rate_change`, `replan_part_prepayment`, `compare_prepay_vs_invest`, `replan_income_change`, `get_minimum_emi`, `get_loan_overview`, `check_rules`, `solve_tenure_for_emi` | Priced options side by side (EMI, months left, total interest, affordability), the standard set plus any the event needs | Hands results to Planner |
| 4 | **Planner** | [built] | The priced options, the borrower's profile, the rule result | `get_loan_overview`, `get_borrower_overview`, `check_rules`, `prioritise_prepayment`, `get_minimum_emi`, `choose_next_step` | One recommended option out of those shown, the reasons (quoting engine figures), and what would change the recommendation. It also chooses the next step in the route | Hands the proposal to Explainer |
| 5 | **Explainer** | [built] | The proposal | none (it only writes) | A plain-language explanation; every number exactly as the engine gave it; assumptions stated; an estimate reminder | The number check, then the person |

**Agent behaviour the screens must make visible**
- May: choose which tools to call; say "stay" when no switch passes; flag a teaser when it is the cheapest; ask the person for a missing value; say two options are close.
- Never: calculate; fill a missing value (not even with zero); recommend something the engine rejected (lock-in, margin, rule breach); apply for or move a loan; use a number that is not the engine's; call anything "guaranteed"; decide.
- Stops and hands over when: a tool refuses; a number is missing and the person does not know it; a lock-in blocks a switch (verdict becomes **Wait**); no option is affordable; options disagree with the rules; the explanation fails the number check three times; the cost cap is reached; a file is not a loan paper, is unreadable, is a picture too unclear to read, holds two loans, lacks amount/rate/tenure, or holds hidden instructions.

---

## 4. End-to-end journeys (what happens, in order, for each kind of event)

Every journey ends at the person. The route is chosen by the agents inside limits code enforces (decision D-039): they may not skip the Explainer or the number check, may not reach approval without a passed number check, may not repeat a step more than its limit (Explainer and number check three times), may not run past 14 steps, may not start with a step that does not fit the event. A refused choice is not a crash: the agent is told what is allowed; three refusals hand the case to a person.

| Event type | Route |
|---|---|
| `letter_uploaded` | Document Reader → person confirms the 16 details (screen 9). Nothing is calculated until they confirm. |
| `rate_change` | Refinance Monitor (what changed, which loans) → Scenario (keep EMI / keep end date / mix / switch to fixed, plus the standard set) → Planner (one recommendation) → Explainer → number check → person |
| `income_change` | Monitor or Scenario → Planner → Explainer → number check → person. A drop shows affordability and stretching each loan; a rise shows raising the EMI. |
| `bonus` | Scenario (prepay or invest; **the person first gives the expected return and whether it is before or after tax**) → Planner → Explainer → number check → person |
| `new_offer` / refinance question | Monitor (switching costs, break-even, margin check, verdict) → Planner (Switch, Stay, Negotiate or Wait) → Explainer → number check → person |
| `borrower_question` | Routed like the closest event; the text is masked |
| Several loans, "which to pay first" | Scenario/Planner use `prioritise_prepayment`, ranked by yearly return after charges |

**Approval step (end of every analysis journey):** the person sees the recommendation, the other options, the explanation and assumptions, then chooses Approve, Change… or Reject… (see section 5).

**Event payload** (what the Event simulator sends): `event_type`, `borrower_id`, `loan_id`, and `detail` per type: rate_change (benchmark, old %, new %, effective date); income_change (new monthly income); bonus (amount, available savings); new_offer (offer_id); letter_uploaded (letter reference); borrower_question (masked text).

---

## 5. The case and the approval rules (drives which buttons are on or off)

A **case** is one event being handled. States: `new → analysing → waiting_for_approval → approved | changed | rejected`. Any step can become `handed_over` (and later resume from its checkpoint) or `failed`.

| Rule enforced in code | What the screen must do |
|---|---|
| Only a person can decide | Approve / Change / Reject are only on the person's screen; no agent button exists |
| A proposal whose numbers did not verify cannot be approved | **Approve is disabled** (greyed, with the reason "numbers not verified"); the person can still reject |
| A change needs a shown option or a reason | "Change…" opens a choice of the options on screen plus a required reason box |
| A rejection needs a reason | "Reject…" requires text |
| A decision is final | After deciding, the bar becomes a read-only record: decision, time, reason |
| After approval | The plan is saved as the new baseline; the screen says "Nothing is sent to any bank" |

**Case state chip** (shown on trace and approval bar): new · analysing · waiting for approval · approved · changed · rejected · handed over · failed.

---

## 6. Screens: the complete inventory (12)

Global chrome on every screen **[from wireframes]**: top navigation with Portfolio · Loan · Events · Trace · Rules (current tab highlighted); a borrower picker; the footer from screen 12 (educational, not financial advice, all data is made up, personal data hidden, "the AI suggests; you decide", mode: demo reader / live AI). Money is shown as ₹ with Indian grouping (₹55,00,000 and "₹29.1 L" in tables), rates to two decimals, dates as "18 Feb 2027".

For every screen: **Purpose · How you arrive · What is on it (data, source) · Actions · States · Where it leads.** Data sources named `engine` mean "from a tested tool; never typed by an AI".

### Screen 1: Portfolio home **[built]**
- **Purpose:** pick a borrower; see all their loans, balances, EMI burden and warnings.
- **Arrive:** the landing screen.
- **Data:** borrower picker (e.g. B0005) with employment tag (salaried / self-employed professional / self-employed business); EMI burden % of income and spare money per month (`get_borrower_overview`); table of loans: loan ID, type and rate type (e.g. "home, floating"), rate now, EMI, balance, months left, an Open button (`get_loan_overview`); warning banners, e.g. "Rate reset due on 18 Feb 2027: tenure grows to 232 months if the EMI stays" (`get_next_reset`); affordability status per borrower (OK, stretched above 50% of income, not affordable when spare money is below zero, flagged).
- **Actions:** change borrower; open a loan; start an event; upload a letter.
- **States:** loading; borrower with one loan; borrower with several loans (DC07); no loans; warning present / none; error (hand-over style).
- **Leads to:** screen 2 (Open), screen 3.

### Screen 2: Loan detail **[built]**
- **Purpose:** where one loan stands today, and how it runs.
- **Data:** loan ID, type, lender; current rate with its build-up "8.45% = repo 5.50 + spread 2.95" tagged "source: engine" (`get_linked_rate`, `get_loan_overview`); EMI, balance, EMIs paid, months left, interest paid so far, rule category; total cost view (`get_loan_total_cost`: total interest, fees, GST, total cost); next reset date and rate (`get_next_reset`); minimum EMI warning if the EMI is too low to repay within the legal maximum tenure (`get_minimum_emi`); for education loans, moratorium interest added (`get_moratorium_interest`). Three charts (see section 10): balance over time (past solid, future dashed); interest against principal per month; EMI against tenure.
- **Note shown:** "Floating rates stay at today's benchmark."
- **Actions:** simulate an event; view rules (screen 10); see refinance options (screen 6).
- **States:** fixed-rate loan (no resets: show "fixed rate, no resets"); floating; education with moratorium; loan with part-prepayments (chart marks them); loan nearly finished; loan inside lock-in.
- **Leads to:** screens 3, 6, 10.

### Screen 3: Event simulator **[built]**
- **Purpose:** start a case with one click.
- **Data/controls:** Repo rate buttons +0.50, +0.25, −0.25, −0.50; Income: input "new monthly income ₹ ___" and Go; Bonus: amount ₹ ___, assumed return % ___, selector before tax / after tax, Go (the return is **required and must come from the person**); New offer: offer picker (e.g. OF0211) and Check; Upload a sanction letter: Choose PDF, which goes to screen 9.
- **Rules:** if the return is blank the Bonus Go is blocked with "I need the return you expect, and whether it is before or after tax. I cannot compare without it." Same pattern for the lender's conversion fee on same-lender repricing (screen 6).
- **Leads to:** screen 4 (a case starts), screen 9.

### Screen 4: Live agent trace **[built]**
- **Purpose:** watch the agents work, step by step, with cost.
- **Data (one block per step, updated live):** step number; agent name; status chip (running / thinking / done / blocked); tool called and its result in one line, e.g. `detect_benchmark_changes → "repo 5.50 → 6.00, 129 loans affected"`; time and cost per step (e.g. "0.4s · ₹0.02"); a "blocked" marker when a hidden instruction was stopped; later steps shown as placeholders ("Explainer · number check · waiting for you"); case state chip; cost so far against the cap (e.g. "₹0.07 of ₹X cap").
- **Event kinds the stream sends:** model call, tool call (tool, arguments), tool result, tool error, blocked, answer (text, cost), case state change (from, to, by).
- **States:** not started; running; waiting for approval; handed over; failed; cost cap reached.
- **Leads to:** screens 5/6/7/8 as results appear; screen 11 on stop.

### Screen 5: Scenario comparison **[built]**
- **Purpose:** the "what if" options side by side.
- **Data:** a table with the base case first, then each scenario: EMI, months left, total interest, change against base (+/−), affordable? (ok / stretched / not affordable). Standard set: benchmark +0.25, +0.50, −0.25, −0.50, income −20%, EMI +10% (`run_standard_scenarios`). After a rate change, four options: keep the EMI, keep the end date, a mix, switch to fixed (`replan_rate_change`). After a part-prepayment: keep EMI and shorten, or keep tenure and lower EMI, with the charge and interest saved (`replan_part_prepayment`). For a bonus: prepay value against invest value, with the return shown (`compare_prepay_vs_invest`). For several loans: ranked table of which to pay first, with yearly return after charges, and loans left out with the reason (`prioritise_prepayment`). Two bar charts: total interest per scenario; months left per scenario.
- **Rules:** a scenario that failed is shown as failed, never hidden; the assumption under each option is stated.
- **States:** all priced; one failed; none affordable (then Planner hands over); base case failed.

### Screen 6: Refinance view **[built]**
- **Purpose:** is switching worth it? Costs, saving, break-even, margin check, verdict.
- **Data:** offer ID and rate against current (e.g. "OF0120 8.20% vs now 9.40%") with a teaser tag; **verdict: Switch / Stay / Negotiate / Wait** (exactly one); switching cost table: processing fee, foreclosure charge (only if the rules allow), other charges, GST 18%, total (`scan_better_offers`); old EMI, new EMI, first-month saving, monthly saving, break-even month, total saving; a chart of running saving against switching cost with the break-even month marked; the **margin check** line: "break-even in month 15, 226 months before the loan ends → pass" (passes only if break-even is in the first half of the months left **and** within 36 months); ranked offers by total cost, with a teaser warning when the cheapest is a teaser (`compare_loan_offers`, best five); same-lender repricing for MCLR loans (`check_same_lender_repricing`, needs the lender's conversion fee **from the person**); decline-alert logic: a declined alert is raised again only if the monthly saving grew by more than 20% (`should_raise_refinance_alert`).
- **Assumption note:** "Floating rates stay at today's benchmark for the rest of both loans."
- **Mandatory wording:** the switch answer is shown as an **estimate to confirm with the bank**.
- **States:** a switch passes; no switch passes ("Stay", with the reason); a lock-in blocks a switch ("Wait" and the lock-in end date); loan has fewer than 12 months left (not scanned); teaser cheapest; person-only value missing (asks).

### Screen 7: Explanation panel **[built]**
- **Purpose:** plain-language explanation with proof.
- **Data:** the explanation text where **every number is marked "✓ engine"**; an Assumptions list (e.g. "floating rates stay at today's benchmark · investment return 8% before tax (you gave this)"); the estimate warning ("Estimate. Confirm with your bank before you act. Not financial advice.").
- **Hidden rule shown as a note on failure:** if a number in the text is not exactly the engine's, the text is rejected and rewritten; after three tries it hands over.
- **States:** passed; rewriting (attempt 1 of 3, 2 of 3); failed three times (goes to screen 11).

### Screen 8: Approval bar **[built]**
- **Purpose:** only the person decides. Always visible while a proposal waits.
- **Data:** "Recommended: …" (e.g. "keep the end date, raise the EMI to ₹33,908.12"); other options shown (e.g. "keep the EMI", "a mix (₹32,634.66)"); a reason box.
- **Buttons:** Approve · Change… ▾ · Reject… . **Approve disabled while numbers are unverified.** Change and Reject require a reason.
- **After the decision:** recorded with time and reason; plan saved as the new baseline; "Nothing is sent to any bank."
- **States:** waiting; approve disabled; deciding; decided (approved / changed / rejected, read-only).

### Screen 9: Upload a letter and confirm the details **[built]**
- **Purpose:** the Document Reader's screen (version B "paper beside", chosen at the prototype step). Served by the web app (endpoints in section 9). Real screenshots: `Agents/document-reader/screenshots/`.
- **Layout:** the letter text on the left with the proof sentences highlighted; the **16 fields** on the right.
- **The 16 fields, in order:** Loan type · Purpose · Lender · Sanction date · First EMI date · Loan amount · Tenure (months) · Moratorium (months) · Rate type · Benchmark · Spread or fixed rate · Rate reset (months) · Processing fee · Part-prepayment charge · Foreclosure charge · Lock-in (months).
- **Each field shows:** label, value (editable), a status chip, the citation, and for uncertain fields the reason plus an "I checked it" control. Statuses and colours: **found** (plain), **uncertain** (amber, with reason), **missing** (red, an empty box to fill in), and after a person acts: "entered by you" / "checked by you".
- **Buttons:** Edit a value; I checked it; Check again (the engine's checks re-run after every edit); **Confirm** (disabled until every field is settled and valid); Cancel (the loan is not used at all); "Carry on anyway" (always answered with a refusal and the reason: incomplete information would give a false answer).
- **Confirmation states:** drafted → **needs you** → **settled** → **confirmed**, or **cancelled**. Every change is recorded with a reason.
- **Screens already built (the nine states):** 01 start; 02 clean letter ready; 03 missing field blocks Confirm; 04 "continue anyway" refused; 05 settled; 06 confirmed; 07 uncertain fields; 08 hidden instruction stopped; 09 two loans in one letter, hand-over.
- **Stop messages (plain reason each):** not a loan paper; unreadable; empty or corrupt; a picture too unclear to read (take a clearer photo); two loans in one file; amount, rate or tenure missing; hidden instruction aimed at the AI (removed and flagged).
- **Privacy shown:** "your name, PAN and account numbers are hidden before any AI reads the letter."

### Screen 10: Rules panel **[built]**
- **Purpose:** which RBI rule applied, and how sure we are.
- **Data:** table of rules with columns Rule · What it says · Applies? · Status (verified, or "secondary source only" for R8 GST); below it, "Charges allowed for this loan: part-prepayment 0% · foreclosure 0% · lock-in none" (`check_rules`); flags where the contract breaks the rules (e.g. DC08: contract's 3.5% charges and 6-month lock-in break R5; the engine never applies a charge the rules forbid).
- **Rule list (R1 to R8) is in section 12.**

### Screen 11: Hand-over and error states **[built, as part of the trace page]**
- **Purpose:** never a blank screen.
- **Layout:** a warning box "I stopped and need you to take over." with **What stopped me** and **What I need**; a checkpoint line ("Checkpoint saved: CP-0007 · Done so far: Monitor ✓ Scenario ✓ Planner ✓"); buttons **Resume from checkpoint** and **Take over**.
- **States to draw:** numbers did not match the engine (3 tries); file is not a loan letter; picture too unclear to read; two loans in one file; amount/rate/tenure missing; hidden instruction stopped; cost cap reached; model unreachable (falls back to the demo reader and says so); a tool refused; no option affordable; a missing value only the person can give (asks, never assumes).

### Screen 12: Disclaimer and privacy note **[built]**
- **Purpose:** a footer on every page.
- **Text:** "LoanPilot is an educational project, not financial advice. All data is made up. Your name, PAN and account numbers are hidden before any AI reads your papers. The AI suggests; **you decide**. Mode: **demo reader** / live AI."

---

## 7. How the screens connect (navigation map)

```
Portfolio (1) ──Open──> Loan detail (2) ──simulate──> Event simulator (3)
      │                        │                              │
      │                        ├──refinance──> Refinance view (6)
      │                        └──rules─────> Rules panel (10)
      │                                               │
      └──upload letter──> Upload & confirm (9)        │ start case
              │ confirmed loan details                 ▼
              └──────────────────────────────> Live agent trace (4)
                                                  │ results appear
                          ┌───────────────────────┼───────────────────────┐
                    Scenario comparison (5)   Refinance view (6)   Explanation panel (7)
                                                  │
                                         Approval bar (8)  ──decision──> saved as baseline
   any step may stop ──> Hand-over and error states (11)   ·   footer on every page: (12)
```

---

## 8. The data the screens show (entities and fields)

All data is synthetic except the RBI repo-rate history. Dataset v1 is frozen. "As of" date is 11 Dec 2026.

**Borrower** (1,000): borrower_id (B0001–B1000), age (23–62), city tier (tier_1/2/3), employment type (salaried / self-employed professional / self-employed business), monthly net income, monthly expenses, liquid savings, credit score (300–900), demo case ID (DC01–DC08 or empty). Derived: EMI share of income, spare money, affordability status.

**Loan** (1,483): loan_id (LN00001…), borrower, lender, loan type (home, car, education, personal, business), purpose (personal/business), sanction date, first EMI date, sanctioned amount, original tenure (home 60–360, car 12–84, education 60–180, personal 12–60, business 12–120 months), moratorium months (education only), rate type (fixed/floating), benchmark (repo, mclr, lender reference rate), spread %, fixed rate %, reset frequency (3, 6 or 12 months), credit score at sanction, processing fee paid, contract part-prepayment charge %, foreclosure charge %, lock-in months, current EMI, outstanding principal, remaining tenure, sanction letter ID (SL0001–SL0060). Maximum tenures: home 360, car 84, education 180, personal 60, business 120.

**Lender** (16, fictional): lender_id, name, type (public bank, private bank, housing finance company, NBFC, small finance bank, fintech).

**Offer** (216): offer_id (OF0001…), lender, loan type, rate type, benchmark, spread or fixed rate, processing fee % with min and max, other charges, minimum credit score, maximum tenure, is balance transfer, is teaser, teaser discount %, valid from/to.

**Life event** (2,176): income change, bonus, part-prepayment, with date and amount.

**Benchmark rates:** RBI repo rate history (real); lender MCLR or reference rate by month.

**Loan details read from a letter (screen 9 record):** the 16 fields above, each with value, citation, status, reason.

**Case:** case ID, event, borrower, loan, state, steps done, checkpoint, proposal, decision (who, when, reason).

**Proposal:** options priced, recommended option, reasons, assumptions, verified flag per number.

**Trace event:** run ID, case ID, kind, tool, arguments, result, cost, time.

---

## 9. Backend endpoints each screen uses (one web app)

| Endpoint | Used by |
|---|---|
| `GET /api/borrowers`, `/api/borrowers/{id}` | Screen 1 |
| `GET /api/loans/{id}`, `/api/loans/{id}/charts` | Screen 2 |
| `POST /api/events` | Screen 3 (starts a case) |
| `GET /api/cases/{id}`, `/api/cases/{id}/stream` (live events) | Screens 4–8 |
| `POST /api/cases/{id}/decision` (approve, change, reject; person only) | Screen 8 |
| `POST /api/cases/{id}/resume` | Screen 11 |
| `POST /api/read`, `/api/read-text`, `/api/read-sample/{sample}`, `/api/demo/{kind}` **[built]** | Screen 9: read a letter |
| `POST /api/{session}/edit`, `check`, `carry-on`, `confirm`, `cancel` **[built]** | Screen 9: the confirmation |
| `POST /api/facts/conversion-fee`, `/api/facts/investment-return` | Screens 3 and 6: the person gives a value only they can give |
| `GET /api/rules/{loan_id}` | Screen 10 |
| `GET /api/health` | Screen 12 and footer: mode and cost so far |

---

## 10. Chart catalogue (all data is ready-made by the engine, `engine/chartdata.py` [built])

| Chart | Where | Series |
|---|---|---|
| Balance over time | Loan detail | balance after every EMI from month 0 to the end; past solid, future dashed; marks part-prepayments |
| Interest against principal | Loan detail | each month's interest, principal and any part-prepayment, with running totals ("where does the money go") |
| EMI against tenure | Loan detail | for each tenure in months: EMI and total interest; never past the legal maximum tenure |
| Break-even curve | Refinance view | running saving from switching month by month against the switching cost; break-even month marked |
| Scenario bars | Scenario comparison | total interest per scenario; months left per scenario; base case first, each change against base |

---

## 11. Words, labels and messages (copy the designer needs)

**Verdicts** (exactly one of): **Switch**, **Stay**, **Negotiate** (ask the current lender to reprice, for example an MCLR loan moving to the repo rate), **Wait** (a lock-in blocks a switch now, or the saving is not there yet). It is advice; the borrower decides. Never "you must".

**Field statuses:** found · uncertain (always with the reason) · missing. **Case states:** section 5. **Affordability:** ok · stretched (EMI burden above 50% of income) · not affordable (spare money below zero) · flagged.

**Tags used on screens:** "✓ engine" (number verified), "source: engine", "teaser", "estimate", "you gave this" (a person-only value), "entered by you", "checked by you", "demo reader" / "live AI", "verified" / "secondary source only" (rules).

**Standard sentences:**
- Missing value: "I need {the missing value} before I can go on. I cannot go on without it. Please give it; I never assume it, not even zero."
- Hand-over: "I stopped and need you to take over. What stopped me: … What I need: …"
- Estimate: "Estimate. Confirm with your bank before you act. Not financial advice."
- Floating assumption: "Floating rates stay at today's benchmark for the rest of the loan."
- Teaser: "The cheapest offer is a teaser: low rate, higher fees. Ranked by total cost over the whole loan."
- Footer: section 6, screen 12.

**Glossary terms to keep in the UI wording:** calculation engine, agent, document reader, refinance monitor, scenario agent, planner, explainer, loan papers, loan details, citation, field status, confirmation, missing information, offer, teaser offer, switching cost, break-even month, margin check, verdict, human decision (see `GLOSSARY.md`).

---

## 12. The rules panel content (R1 to R8)

| ID | Rule | Status |
|---|---|---|
| R1 | No foreclosure or part-prepayment charge on floating-rate term loans to individuals for non-business purposes (banks and NBFCs) | Verified |
| R2 | For loans sanctioned or renewed on or after 1 Jan 2026: no pre-payment charges on floating-rate loans to individuals for non-business purposes, and no minimum lock-in | Verified |
| R3 | At a floating-rate reset on an EMI-based personal loan, the lender must offer a higher EMI, a longer tenure or a mix, and the option to prepay; a switch to fixed is at the lender's option (since 1 Oct 2025); no negative amortisation | Verified (corrected) |
| R4 | Fixed-rate loans: charges follow the lender's disclosed policy; a charge not disclosed in the sanction letter, agreement and key facts statement cannot be charged; on the amount prepaid | Verified |
| R5 | Floating-rate business loans sanctioned on or after 1 Jan 2026: no charges for commercial banks and the largest NBFCs; none up to ₹50 lakh for small finance banks and mid-layer NBFCs; where no charge is allowed, no lock-in either | Verified |
| R6 | Banks link new floating retail and small-business loans to an external benchmark, reset at least every 3 months; existing MCLR loans continue | Verified |
| R7 | The external-benchmark rule covers banks only; housing finance companies and NBFCs may use their own reference rate | Verified |
| R8 | GST at 18% on processing fees and on prepayment or foreclosure charges; none on the loan amount or interest | **Secondary sources only** (shown whenever it changes an answer) |

Rule category per loan (from `get_loan_overview`) decides which rules apply. The engine applies only the charges and lock-in the rules allow, never the raw contract terms.

---

## 13. Fixed numbers the screens may quote

| Item | Value |
|---|---|
| Margin check | Break-even in the first half of the months left and within 36 months |
| Minimum months left worth scanning for a better offer | 12 |
| Repeat a declined alert | Only if the monthly saving grew by more than 20% |
| Standard scenarios | Repo ±0.25 and ±0.50 points, income −20%, EMI +10% |
| Stretched affordability | EMI above 50% of income |
| GST | 18% on fees and charges |
| Number check retries | 3, then hand-over |
| Step limit | 14 steps per route |
| Best offers shown | Offers: best 5 by total cost; refinance scan: best 3 |
| Cost cap | Per run and per day, set when the live AI is connected (shown as "₹x of ₹cap") |

---

## 14. Demo cases: the eight stories the screens must handle (use as test flows)

| ID | Borrower / loan | What the screens must show |
|---|---|---|
| DC01 | B0001 / LN00001 (home, floating, 9.40%) | **Switch pays.** Offer OF0211 at 8.35%; break-even in month 15 of 241; total saving ₹7,91,344.70 against a switching cost of ₹49,700 (first-month saving ₹3,475); margin check passes |
| DC02 | B0002 / LN00002 (home, 11 months left) | **Stay.** No switch pays; the reason is shown |
| DC03 | B0003 / LN00003 (personal, fixed 16.80%) | Prepaying costs more than it seems; the charge is shown before the person decides |
| DC04 | B0004 / LN00004 (home, ₹3,00,000 bonus) | Prepay or invest side by side; the person gives the return first (e.g. 8% before tax); at 8%, prepaying is worth ₹10,54,734 against investing ₹9,85,506; the person decides |
| DC05 | B0005 / LN00005 (home, floating) | Tenure stretches after a rate hike: 171 months left, 232 in all against 180 originally; options: raise the EMI, prepay, accept the longer tenure |
| DC06 | B0006 / LN00006 (home, teaser) | The teaser OF0211 is the cheapest on total cost, flagged as a teaser with its fees (the story was changed, not the data, D-038) |
| DC07 | B0007 / LN00007–09 (home, car, personal) | Which loan to pay first: the 20.45% personal loan (15.65% a year after charges), then the home loan, then the car loan |
| DC08 | B0008 / LN00010 (business, NBFC, 2026) | Business-loan rules: the contract's 3.5% charges and 6-month lock-in break R5 and are flagged; no charge applies |

The tool results for each case are in [demo-cases-results.md](../docs/demo-cases-results.md).

---

## 15. What is built and what is not (so the designer knows what is real)

| Part | Status |
|---|---|
| Data (frozen v1; v1.1 with 60 sample letters), calculation engine, rules R1–R8, guards, 49 skills, 25 tools, MCP server, output gates, hidden-instruction screening, role-card tool lists, case state machine, routing limits, chart data | [built], 26 tools since 18 Dec |
| Agent 1: Document Reader and screen 9 (nine states) | [built] with the scripted demo reader; accuracy 960 of 960 fields on 60 letters, 307 of 307 difficult letters |
| Agents 2 to 5 (Monitor, Scenario, Planner, Explainer) | [built] 18 Dec |
| Orchestrator, approval flow, checkpoint and resume, backend for all agents, live trace, storage | [built] 19 Dec |
| Screens 1–3 | [built] 19 Dec |
| Screens 4–8 | [built] 19 Dec |
| Screens 10–12 and the upload screen joined to the rest | [built] 19 and 20 Dec |
| The 3D website, sign-in, Try it, How it works, Trust, Team, Demo tour, Ask LoanPilot | [built] 20 to 22 Dec; not in this plan |
| Demo cases end to end | [built] all eight, 19 Dec, on the demo model |
| Live AI connection | [built] on Google Gemini, 20 Dec (D-061). Still to do: the 8 demo cases and the Document Reader accuracy on the live AI |

Dates: code complete Mon 21 Dec 23:00; feature freeze and release candidate Tue 22 Dec 18:00; exhaustive testing Wed 23 Dec; v1.0 tagged by 20:00; **Expo Thu 24 Dec**.

---

## 16. Design constraints and open choices

**Fixed (do not design against these):** one web page served by the backend, plain JavaScript, no build step; live trace by server-sent events; case storage in a local SQLite file; every screen must work with the demo reader; every number comes from the engine; never an AI-typed figure; never a blank error screen; Approve is never available while numbers are unverified; a missing person-only value (conversion fee, expected return) is always asked, never defaulted.

**Open (the designer can propose):** colour and visual style; whether the nav is top or side; how the trace is laid out on a small screen (every screen is to be checked on two sizes on 23 Dec); the exact wording of the plain-language explanations; icons.

**Assumptions to keep in view:** all data is synthetic; floating rates are held at today's benchmark; no tax benefits are modelled; the EMI stays the same when a floating rate changes and the tenure changes instead.

---

## 17. The skills behind the screens (49 repeated tasks, for reference)

| Group | Skills (number: what it does, who does it) |
|---|---|
| A. Taking in a loan | 01 read the loan document (AI) · 02 hide personal data (code) · 03 check the loan details (code) · 04 confirm the loan details (person) · 05 work out the rule category (code) · 06 link a floating loan to its benchmark (code) · 07 build the borrower's picture (code) |
| B. Planning | 08 EMI · 09 month-by-month schedule · 10 total cost · 11 tenure or amount for a chosen EMI · 12 affordability · 13 compare offers on total cost (all code) · 14 recommend a plan (AI) |
| C. Watching | 15 benchmark change · 16 next reset rate · 17 life events · 18 scan for a better deal · 19 refinance alert (AI + code) · 20 loan status |
| D. Re-planning | 21 rate change · 22 part-prepayment · 23 prepay or invest · 24 income drop · 25 income rise · 26 minimum EMI · 27 moratorium interest · 28 which calculations an event needs (AI) · 49 which loan to pay down first |
| E. What-ifs | 29 set up the scenario set (AI) · 30 run scenarios · 31 compare scenarios |
| F. Refinancing | 32 switching cost · 33 break-even · 34 margin check · 35 same-lender repricing · 36 recommend switch, stay or negotiate (AI) |
| G. Rule checks | 37 prepayment charge rules · 38 flag rule breaches |
| H. Explaining and deciding | 39 explain the result (AI) · 40 verify every number (code) · 41 ask the person to approve (person) · 42 record the decision · 43 save the approved plan as the baseline |
| I. Safety | 44 screen uploads for hidden instructions · 45 hand over to a person · 46 retry a failed step (3 tries) · 47 save a checkpoint · 48 log and cap the cost |

---

## 18. Where to look for more

| Need | File |
|---|---|
| Every file in the repo, mirrored by folder | [intermediate-repo-structure.md](intermediate-repo-structure.md) |
| System architecture and contracts | [architecture.md](../docs/architecture.md) |
| Day-by-day plan and status | [plan.md](../docs/plan.md), [progress-tracker.md](../docs/progress-tracker.md) |
| Existing low-fidelity wireframes | [wireframes/index.html](../docs/wireframes/index.html) |
| The built screen's screenshots | `Agents/document-reader/screenshots/` |
| Formulas and rules | [assumptions-and-rules.md](../docs/assumptions-and-rules.md) |
| Data columns | [data-dictionary.md](../docs/data-dictionary.md) |
| Demo case details and tool results | [demo-cases.md](../docs/demo-cases.md), [demo-cases-results.md](../docs/demo-cases-results.md) |
| The 25 tools (MCP server card) | [mcp/server-card.md](../docs/mcp/server-card.md) |

---

## 18. What the website added or changed since this plan (23 December 2026)

| Page or part | What it is |
|---|---|
| Sign in | Email and password, Continue with Google, or a new account. Starting a case, reading a letter and deciding need it |
| Home sphere | Floating cards: your own cases and letters, what LoanPilot can do, or the demo cases |
| Try it | The eight demo cases, run live or read as recorded runs |
| How it works, Trust, Team | The agents and tools; how it was tested and what it gets wrong; the people and the material |
| Over every page | The full-screen menu, the Demo tour, Ask LoanPilot (signed-in people), the footer with the AI mode and the news status |
| Navigation | Portfolio · Loan · Rules · Events · Trace · Upload. Nothing is greyed out: a page with nothing chosen lets you choose |
| Events | The real rate changes the engine found, instead of ± buttons; every offer at once; which loan to pay down first |
| Portfolio and Loan | News banners from the news search engine |
| Explanation and Approval | Two pages; a bar on every page of a case that waits for you |
| Trace | Holds the hand-over with its form, and the paused state for the AI's daily limit |
| Approval | Only the person who started a case decides; an optional PIN; the record says who decided |
| Footer | "Not financial advice" was removed on 22 December (D-071); the disclaimer is a page of its own |
