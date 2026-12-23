# User flow

The borrower is the only user in version 1. Every flow starts with an **event** and ends at the person, who approves, changes or rejects. Nothing is sent to any bank.

Sources: [architecture.md](../architecture.md) (routing and cases), the [wireframe source](../../Project-architechture/intermediate-wireframe-source.md) (journeys) and `src/loanpilot/workflow/`.

## The flow in one line

enter loan (upload and confirm a sanction letter) → compare (offers, scenarios, switching) → pick (the person approves, changes or rejects) → monitor (events and the benchmark are watched) → alert (a better deal or a rate change starts a new case)

## The big picture

```mermaid
flowchart LR
  A[Upload a sanction letter] --> B[Document Reader: 16 details with proof]
  B --> C{Person confirms?}
  C -- no, edits or fills in --> B
  C -- yes --> D[Confirmed loan details]
  D --> E[Event: rate change, income change, bonus, new offer, question]
  E --> F[Refinance Monitor / Scenario: what changed, priced options]
  F --> G[Planner: one proposal]
  G --> H[Explainer: plain words]
  H --> I{Number check passed?}
  I -- no, up to 3 tries --> H
  I -- yes --> J[Person approves, changes or rejects]
  J --> K[Decision recorded; approved plan saved as baseline]
  K -. monitored .-> E
  F -. any failure .-> X[Hand-over to a person with a saved checkpoint]
  H -. any failure .-> X
```

## Step by step

1. **Enter the loan.** The borrower uploads the sanction letter (screen 9): a PDF, or photos of its pages, or a scanned PDF, read by OCR on their own computer (D-060). Personal data is hidden, hidden instructions are screened, and the reader reports 16 fields, each found, uncertain (with the reason) or missing.
2. **Confirm.** The borrower edits, fills in or checks each field. The engine's checks re-run after every change. Confirm stays off until every field is settled and valid. Cancel discards the loan. Nothing is calculated before confirmation.
3. **An event arrives.** The event simulator (screen 3) or the Monitor starts a case with one of six event types: `letter_uploaded`, `rate_change`, `income_change`, `bonus`, `new_offer`, `borrower_question`.
4. **The agents work.** The route is chosen by the agents inside limits that code enforces (decision D-039). The live trace (screen 4) shows each step, the tool called and the cost.
5. **Compare.** Priced options appear side by side (screen 5); for a refinance question the verdict, switching costs, break-even and margin check appear (screen 6).
6. **Explain.** The Explainer writes in plain words. Every number must match the engine exactly; otherwise the text is rejected and rewritten (screen 7).
7. **Pick.** The approval bar (screen 8) is the only place a decision is made: Approve, Change… or Reject…. Approve is disabled while numbers are unverified.
8. **Record.** The decision is saved with who, when and why. An approved plan becomes the loan's new baseline.
9. **Monitor and alert.** The Monitor watches for the next event. A declined refinance alert is repeated only if the monthly saving has grown by more than 20%.

## Routes by event type

| Event | Route |
|---|---|
| `letter_uploaded` | Document Reader → person confirms the details |
| `rate_change` | Monitor → Scenario → Planner → Explainer → number check → person |
| `income_change` | Monitor or Scenario → Planner → Explainer → number check → person |
| `bonus` | Scenario (the person first gives the expected return and whether it is before or after tax) → Planner → Explainer → number check → person |
| `new_offer` or refinance question | Monitor → Planner (Switch, Stay, Negotiate or Wait) → Explainer → number check → person |
| `borrower_question` | Routed like the closest event; the text is masked |
| Several loans, "which to pay first" | Scenario or Planner use the prepayment ranking (yearly return after charges) |

## Limits code enforces on every route

- The agent cannot skip the Explainer or the number check.
- Approval is reachable only after a passed number check (a letter's confirmation is the exception).
- Each step has a repeat limit; the Explainer and number check get three tries, then a hand-over.
- A route runs at most 14 steps.
- A route cannot start with a step that does not fit the event.
- A refused choice is not a crash: the agent is told what is allowed. Three refusals hand the case to a person.

## The case

`new → analysing → waiting_for_approval → approved | changed | rejected`; any step can become `handed_over` (and resume from its checkpoint) or `failed`; `analysing` becomes `paused` when the AI's daily limit runs out, and carries on by itself from its checkpoint when the limit resets (D-066).

| Rule enforced in code | Effect on the flow |
|---|---|
| Only a person can approve, change or reject | An agent's attempt is refused |
| A proposal whose numbers did not verify cannot be approved | It can only be rejected |
| A change must name a shown option or give a reason | The "Change…" control needs one of the two |
| A rejection needs a reason | The reason box is required |
| A decision is final | The approval bar becomes a read-only record |

## When the flow stops

The agent stops and hands over, with a plain reason, when: a file is not a loan paper, is unreadable, empty or corrupt, or a picture too unclear to read; a file holds two loans; amount, rate or tenure is missing; a hidden instruction is found; a tool refuses; a value only the person can give is missing and they do not know it; a lock-in blocks a switch (verdict Wait); no option is affordable; the explanation fails the number check three times; or the cost cap is reached.

## Status

Everything on this page is built: all five agents, the orchestrator and every screen. See the [screen flow as built](../wireframes/screen-flow.html). The live-AI runs of the eight demo cases are still to do ([progress tracker](../progress-tracker.md)).
