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
- **Re-planning:** the effect of a rate change, a part-prepayment (reduce EMI or reduce tenure) or an EMI increase.
- **Prepay vs invest:** interest saved by prepaying, compared with the value of investing the same amount at a stated, assumed return.
- **Refinancing:** total switching cost, monthly saving and break-even month.
- **Rule checks:** charges and limits that apply to each loan type (see [assumptions and rules](assumptions-and-rules.md)).

### 2. Data

- **Loan profiles:** made-up borrowers and loans, stored in `data/`.
- **Rate table:** market interest rates by loan type and lender, stored in `data/` and updated by hand or provided by the professor.

### 3. AI agents (initial proposal)

| Agent | Job |
|---|---|
| Document Reader | Reads a loan sanction letter or statement and extracts the loan details (amount, rate, tenure, fees, charges). The person confirms the extracted values. |
| Planner | Builds the loan plan and re-plans it when the rate, income or a bonus changes, by calling the calculation engine. |
| Refinance Monitor | Compares the loan with the rate table and asks the engine whether switching saves money after costs. Raises an alert once the break-even point is crossed. |
| Explainer | Turns the engine's results into a plain-language explanation, quoting the exact numbers used. |

### 4. Human approval

Every recommendation is shown to the person with its numbers and assumptions. Nothing is treated as decided until they approve it.

## How a request flows

1. The person enters a loan, or uploads a document that the Document Reader extracts.
2. The person confirms the loan details.
3. An event happens: a rate change, an income change, a bonus, or a new rate in the rate table.
4. The Planner or Refinance Monitor decides which calculations are needed and calls the engine.
5. The engine returns exact results.
6. The Explainer presents the options and the recommendation, with the numbers.
7. The person approves or rejects.

## Open decisions

These have not been decided yet:

- Which AI model and API the agents will use, and how it is accessed.
- What the user interface will be (for example a command-line tool or a web app).
- Which document formats the Document Reader will accept.
