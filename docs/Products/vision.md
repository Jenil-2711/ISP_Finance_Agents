# Vision

## The problem

Taking a loan is one of the biggest financial decisions most people make, but the tools they get are simple EMI calculators. They show one number for one moment and do not help when something changes. Borrowers struggle with four questions:

1. **Choosing a loan.** Offers differ in rate, tenure, processing fee and other charges. The lowest EMI is often not the cheapest loan over its whole life.
2. **Choosing a tenure.** A longer tenure lowers the EMI but raises the total interest. Few borrowers see the trade-off.
3. **Re-planning when life changes.** A rate reset, an income change or a bonus forces a choice: change the EMI, change the tenure, prepay, or invest instead.
4. **Switching lenders.** Another lender may offer a lower rate, but switching has costs (processing fee, foreclosure charge, legal and valuation fees). Borrowers rarely know whether, or when, it saves money.

Source: [problem-statement.md](../problem-statement.md).

## The idea in one sentence

LoanPilot is an AI agent that plans a loan, re-plans it when life changes, and says whether switching lenders really saves money. It combines two ideas into one engine: the **Dynamic Loan Planner** and the **Refinancing and Balance-Transfer Agent** (decision D-001, see [001](../decisions/001-loan-lifecycle-agent.md)).

## The principle

> The AI reasons, code enforces, humans decide.

| Part | Does | Never does |
|---|---|---|
| Agents (AI) | Read papers, notice events, choose which calculation to run, compare results, explain | Arithmetic, applying a rule, or the final decision |
| Calculation engine and rules (code) | Every number and every rule check | Guess, or use an unstated assumption |
| Guards (code) | Hide personal data, screen documents, check every number in an explanation, cap the cost | Trust an agent |
| Cases (code) | Hold the state of one event and enforce who may do what | Let an agent approve |
| The person | Confirms details, approves, changes or rejects | Nothing happens without them |

## Target user

- Individual borrowers in India with a home, car, education or personal loan, or comparing offers for one.
- Small-business owners with a small-enterprise term loan (business loan).

Version 1 has one kind of user: **the borrower**, who is the decision-maker. The Expo audience watches the same screens.

| What the borrower needs | How the product serves it |
|---|---|
| Plain words | The Explainer writes in everyday language |
| Trust in the numbers | Every number is tagged as verified by the engine; assumptions are listed next to results |
| Control | Only the person approves, changes or rejects; a change or rejection needs a reason; nothing is sent to any bank |
| Privacy | Name, PAN and account numbers are hidden before any AI reads the papers |
| Never a dead end | Every failure ends in a visible hand-over with a saved checkpoint |

## What the agent does

Five agents, each with one job and one hand-off (see [agents.md](../Architecture/agents.md)):

| Agent | Job | Status |
|---|---|---|
| Document Reader | Reads a sanction-letter PDF and shows the loan details with proof for the borrower to confirm | Built (scripted demo reader; live AI not yet connected) |
| Refinance Monitor | Watches for rate changes, income changes, bonuses and better offers | To build (role card written) |
| Scenario | Sets up "what if" options and has the engine price each one | To build (role card written) |
| Planner | Picks the best priced option and proposes it | To build (role card written) |
| Explainer | Explains the proposal in plain words, using only the engine's figures | To build (role card written) |

What LoanPilot answers: which offer is cheapest by total cost; how EMI trades off against tenure; what to do after a rate change, income change or bonus (including prepay vs invest); and whether a switch saves money after all switching costs, with an alert when the break-even point is crossed. The Refinance answer is exactly one **Verdict**: Switch, Stay, Negotiate or Wait.

## What it does not do (out of scope)

- It does not apply for, approve or move any loan. The borrower carries out every decision.
- It does not fetch live bank rates. It uses a synthetic rate table built on the real RBI repo-rate history.
- It gives no personalised financial, tax or legal advice. It is an educational project.
- It stores no real customer data; all borrowers, loans, lenders and offers are synthetic.
- The Document Reader reads text PDFs, scanned PDFs and photos of a letter's pages; scans are read by OCR on the borrower's own computer (D-059, superseding D-034). Handwriting is not read.

## How we will know it works

- Every calculation matches a hand-worked or independently checked example in the automated tests.
- For each of the 8 [demo cases](../demo-cases.md), LoanPilot gives a correct recommendation and a clear explanation, and waits for the person to approve it.

## Where the project stands

As of 16 December 2026 the data, calculation engine, rules, guards, 49 skills, 25 tools, MCP server, case state machine, routing limits, chart data and agent 1 (Document Reader) are built and tested. Agents 2 to 5, the orchestrator, the backend for all agents and screens 1 to 8 and 10 to 12 are still to build. Details: [progress-tracker.md](../progress-tracker.md) and [roadmap.md](../Planning/roadmap.md).

The team: Jenil Charadva and Jay Patel, for the course *Reimagining Finance with Agentic AI* (Ahmedabad University, Professor Arun Gupta). Final demo at the Expo on 24 December 2026.
