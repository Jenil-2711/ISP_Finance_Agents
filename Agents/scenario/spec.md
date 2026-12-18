# Spec: Scenario agent (agent 3), version 1

Status: done (built 18 Dec 2026)
Vocabulary: see `GLOSSARY.md`. Decisions: `docs/adr/0001-never-assume-a-missing-value.md`, D-039 (routing), D-042 (below).
Role card: [role-card.md](role-card.md). Skills: 29 (set up), 30 (run), 31 (side by side).

## Problem Statement

When a rate rises, an income falls, a bonus arrives or the borrower asks "what if", there are several ways to respond and each one costs a different amount. The borrower, and the Planner after it, need every option priced side by side. If an AI is allowed to write the prices, one wrong digit makes the options look exact and be false. If an AI is allowed to fill in the numbers only the borrower can know (a bonus amount, the return they expect from investing), the answer is built on a guess.

## Solution

The **Scenario agent** is given an event and a borrower. The AI chooses which "what if" options the event needs and has the **Calculation engine** price each one through its tools. Code, not the AI, builds the table of priced options from the tools' own results, so every figure equals the engine's. The agent never chooses the best option (the **Planner** does), and never chooses a value only the borrower can give: if one is missing it stops and asks (ADR 0001).

## User Stories

1. As a borrower, I want every option priced by the engine, so that no figure comes from the AI.
2. As a borrower, I want the options side by side (EMI, months left, end date, total interest, affordability), so that I can compare them.
3. As a borrower, I want to see what each option assumes, so that I know what it rests on.
4. As a borrower, I want only the options my event needs, so that I am not buried in cases.
5. As a borrower, I want my own what-if (a bonus, a new income, a fixed rate) priced with my numbers and no others.
6. As a borrower, I want to be asked for the return I expect from investing, and never have one assumed, so that "prepay or invest" is built on my number.
7. As a borrower, I want a prepayment charge shown, so that a prepayment that costs more than it seems is visible.
8. As a borrower, I want a scenario that fails shown with its reason, so that nothing is quietly dropped.
9. As a borrower, I want a hand-over to a person if the base case fails or my EMI cannot repay the loan, so that I am never shown a wrong plan.
10. As a borrower, I want the agent to look only at my own loans.
11. As the Planner, I want the options as data, with the engine's raw results, so that I choose from priced options only.
12. As the project team, I want every option on all 1,483 loans to equal the engine's figures, so that we know the code around the AI loses nothing.

## Implementation Decisions

- **Highest seam:** `run_scenario_agent(request, svc, runtime, run_id)` returns a `ScenarioOutcome`; `run_or_hand_over` adds a saved checkpoint and a hand-over note on any stop. The model sits behind the swappable client, so the whole agent is tested offline.
- **The table is built by code** from the tool results (`_options_in`), by recognising the engine's own option and scenario-row shapes. The AI's words are never a source of figures.
- **Tools:** exactly the nine on the role card (the runtime refuses any other). Each is wrapped so that: a loan or borrower other than the request's is refused; an amount must be one the person named; a new income must be the one the person gave; a fixed rate may only be priced if the person gave it.
- **Stops, decided by code, not by the AI:** a tool that needs a value only the person can give ends the outcome as `needs_information` and lists exactly what is needed, even if the AI forgets to ask. A failed base case, an EMI too low to repay the loan, a calculation the engine marks "hand over", the cost cap, or nothing priced: hand-over with a checkpoint. Any other refused or failed scenario is recorded in `failed` and the rest carry on.
- **The AI's note is number-checked** (skill 40's checker): a figure that is in no tool result removes the whole note. The options table does not depend on the note.
- `ScenarioRequest` holds the numbers the person gave; the investment return is given to the service beforehand (`give_investment_return`), never through the agent.
- A small enabling change in the runtime: a tool refusing for a missing person-given value now raises `NeedsInformation`, so code can see "stop and ask" without reading text (also used by the Refinance Monitor later).

## Testing Decisions

- Tests check outside behaviour on the fake client: a rate rise on DC05, a bonus on DC04 (return given, and not given), an income drop on DC07's borrower, a failing scenario recorded, base case failure, negative amortisation, cost cap, nothing priced, the person's-values guards, the note check, duplicates.
- Accuracy: all open loans, every option compared with the engine (`scenario_eval.py`, [reports/accuracy-report.md](reports/accuracy-report.md)); a sample of 8 demo cases and 60 loans runs in the test suite.

## Out of Scope

Choosing or recommending an option (Planner), explaining (Explainer), deciding when to run (the orchestrator, L5), changing any scenario sizes (the standard set is the proposed one agreed on 12 Dec), and the live AI (not connected yet).

## Further Notes

The standard scenario set and its sizes are still the "proposed" default of skill 29's open decision.
