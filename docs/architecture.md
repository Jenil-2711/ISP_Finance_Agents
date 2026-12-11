# Architecture

This is the first draft of the design. It will change as the project is built, and each change will be recorded in [`project-evolution/`](../project-evolution/README.md).

## Guiding principle

> The AI reasons, code enforces, humans decide.

| Part | Responsible for | Never does |
|---|---|---|
| AI agents | Reading documents, noticing changes, choosing which calculation to run, comparing results, explaining them | Doing arithmetic itself, or making the final decision |
| Calculation engine (code) | Every number: EMI, amortisation, total cost, prepayment effect, break-even, rule checks | Guessing or using unstated assumptions |
| Person | Approving or rejecting every decision | Nothing is done without them |

## Components

### 1. Calculation engine (Python, deterministic, fully tested)

- **EMI and amortisation:** EMI for a given amount, rate and tenure; the month-by-month schedule of interest, principal and balance.
- **Loan comparison:** total cost of each offer, including fees.
- **Rate path:** a floating loan's rate at any date, from its benchmark (repo rate, MCLR or lender reference rate), its own spread and its reset frequency.
- **Re-planning:** the effect of a rate change, a part-prepayment (reduce EMI or reduce tenure) or an EMI increase.
- **Prepay vs invest:** interest saved by prepaying, compared with the value of investing the same amount at a stated, assumed return.
- **Refinancing:** total switching cost, monthly saving and break-even month.
- **Rule checks:** whether a prepayment or foreclosure charge may be charged, and other limits, decided by one tested function per rule from the loan's type, purpose, rate type and sanction date (see [assumptions and rules](assumptions-and-rules.md)). The data holds only the contract terms; the rules live in code.

### 2. Data

One synthetic dataset, frozen as version 1 and used for the whole project. It is specified in the [data dictionary](data-dictionary.md).

- **Borrowers, lenders and loans:** made up, identified by ID only.
- **Benchmark rates:** the real, public RBI repo rate history.
- **Rate table:** each lender's spread (floating) or fixed rate by loan type and month. A floating loan's rate is the benchmark plus its spread.
- **Offers:** derived from the rate table and the fee schedule, including a few deliberate teaser offers.
- **Life events:** income changes, bonuses and part-prepayments. Rate resets are calculated, not stored.
- **Demo cases:** 8 hand-built borrowers (see [demo cases](demo-cases.md)).

### 3. AI agents (initial proposal)

| Agent | Job |
|---|---|
| Document Reader | Reads a loan sanction letter or statement and extracts the loan details (amount, rate, tenure, fees, charges). The person confirms the extracted values. |
| Planner | Builds the loan plan and re-plans it when the rate, income or a bonus changes, by calling the calculation engine. Chooses between the options the Scenario agent has worked out. |
| Scenario | Sets up "what if" cases, such as the repo rate rising or falling, income dropping, a bonus arriving or the EMI being raised, and runs each one through the calculation engine so the Planner and the person can compare them. |
| Refinance Monitor | Compares the loan with the rate table and asks the engine whether switching saves money after costs. Raises an alert once the break-even point is crossed. |
| Explainer | Turns the engine's results into a plain-language explanation, quoting the exact numbers used. |

### 4. Human approval

Every recommendation is shown to the person with its numbers and assumptions. Nothing is treated as decided until they approve it.

## How a request flows

1. The person enters a loan, or uploads a document that the Document Reader extracts.
2. The person confirms the loan details.
3. An event happens: a rate change, an income change, a bonus, or a new rate in the rate table.
4. The Planner or Refinance Monitor decides which calculations are needed. The Scenario agent sets up the "what if" cases. They call the engine.
5. The engine returns exact results.
6. The Explainer presents the options and the recommendation, with the numbers.
7. The person approves or rejects.

## Open decisions

These have not been decided yet:

- Which AI model and API the agents will use, and how it is accessed.
- What the user interface will be (for example a command-line tool or a web app).
- Which document formats the Document Reader will accept.
