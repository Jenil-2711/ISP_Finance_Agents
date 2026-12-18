# Spec: Scenario agent (agent 3), version 1

Status: done (built 18 Dec 2026, changed after the grilling and the independent review the same day)
Vocabulary: see `GLOSSARY.md`. Decisions: `docs/adr/0001-never-assume-a-missing-value.md`, D-039 (routing), D-042, D-044 (below).
Role card: [role-card.md](role-card.md). Skills: 29 (set up), 30 (run), 31 (side by side).
Prototype: `Agents/scenario/prototype/` (version A, "one table", was chosen).

## Problem Statement

When a rate rises, an income falls, a bonus arrives or the borrower asks "what if", there are several ways to respond and each one costs a different amount. The borrower, and the Planner after it, need every option priced side by side. If an AI is allowed to write the prices, one wrong digit makes the options look exact and be false. If an AI is allowed to fill in the numbers only the borrower can know (a bonus amount, the return they expect from investing) or to try numbers of its own, the answer is built on a guess.

## Solution

The **Scenario agent** is given an event and a borrower. The AI chooses which "what if" options the event needs and has the **Calculation engine** price each one through its tools. Code, not the AI, builds the table of priced options from the tools' own results, so every figure equals the engine's, and the AI writes no text into the outcome. The person can also ask to try their own change. The agent never chooses the best option (the **Planner** does), never chooses a value only the borrower can give, and leaves out nothing the person asked for: it is priced, refused with a reason, or the run hands over.

## User Stories

1. As a borrower, I want every option priced by the engine, so that no figure comes from the AI.
2. As a borrower, I want the options side by side (EMI, months left, end date, total interest, affordability, the change from today), so that I can compare them.
3. As a borrower, I want to see what each option assumes, so that I know what it rests on.
4. As a borrower, I want only the options my event needs, so that I am not buried in cases.
5. As a borrower, I want my own what-if priced with my numbers and no others: a bonus or prepayment amount, a new income, a fixed rate.
6. As a borrower, I want to try my own change: my EMI up or down by a rupee amount or a percentage, the benchmark up or down by some points from a date, my income up or down by a percentage.
7. As a borrower, I want to be asked for the return I expect from investing, and never have one assumed, so that "prepay or invest" is built on my number.
8. As a borrower, I want a prepayment charge shown, and a prepayment bigger than my savings marked as one I cannot afford.
9. As a borrower, I want a scenario that fails shown with its reason, so that nothing is quietly dropped.
10. As a borrower, I want everything I asked for priced, refused with a reason, or handed to a person, so that nothing I named is silently left out.
11. As a borrower, I want a hand-over to a person if the base case fails or my EMI cannot repay the loan, so that I am never shown a wrong plan.
12. As a borrower, I want the agent to look only at my own loans, and my name never to reach the AI or a hand-over note.
13. As the Planner, I want the options as data, with the engine's raw results, so that I choose from priced options only.
14. As the project team, I want every option on all 1,483 loans to equal the engine's figures, so that we know the code around the AI loses nothing.

## Implementation Decisions

- **Highest seam:** `run_scenario_agent(request, svc, runtime, run_id)` returns a `ScenarioOutcome`; `run_or_hand_over` adds a saved checkpoint and a hand-over note on any stop. The model sits behind the swappable client, so the whole agent is tested offline.
- **The table is built by code** from the tool results (`_options_in`), by recognising the engine's own option and scenario-row shapes. The AI writes no text into the outcome (grilling S5): there is no note. The assumptions are fixed text per tool, plus the investment return the person gave.
- **Tools:** exactly the ten on the role card, including `run_custom_scenario` (D-044). Each is wrapped so that: a loan or borrower other than the request's is refused; an amount must be one the person named; a new income must be the one the person gave; a fixed rate may only be priced if the person gave it; a custom change must match one the person gave exactly; the end date to aim for (`target_months`) is never the AI's.
- **Custom what-ifs (S4):** `WhatIf` in the request holds the person's change in four forms: EMI in rupees, EMI percent, a benchmark move in points from a date (floating loans only, not before today), income percent. The engine's `Scenario` gained an EMI change in rupees. An EMI cut to nothing, or a move the loan cannot take, is recorded as a failed scenario beside the base case.
- **Stops, decided by code, not by the AI:** a tool that needs a value only the person can give ends the outcome as `needs_information`; a bonus without the person's return asks for it even if the AI never tried the comparison. The engine's own hand-over signal (`MustHandOver`: a failed base case, an EMI too low to repay the loan, a loan past its maximum tenure) ends in a hand-over with a checkpoint, as does the cost cap, nothing priced, or something the person gave that was neither priced nor refused. Any other refused or failed scenario is recorded in `failed` and the rest carry on.
- An EMI the rules require to be raised is shown as a warning. A prepayment bigger than the borrower's savings is marked "not affordable" by the engine.
- A small enabling change in the runtime and tool layer: typed `NeedsInformation` and `ToolHandOver` errors, so code never reads the words of an error.

## Testing Decisions

- Tests check outside behaviour on the fake client: a rate rise on DC05, a bonus on DC04 (return given, not given, never tried), an income drop, the person's own what-ifs in each form, failures recorded, base case failure and negative amortisation (real engine failures, on a fixed-rate loan), cost cap, nothing priced, unpriced requests, the guards on the person's values, personal data, duplicates.
- Accuracy: all open loans, every option compared with the engine ([reports/accuracy-report.md](reports/accuracy-report.md)); a sample of 8 demo cases and about 60 loans runs in the test suite. Its scope is stated honestly: it checks the table, not the engine's maths.
- Review: [reports/review.md](reports/review.md). Every enforcement rule was broken on purpose and a test failed each time.

## Out of Scope

Choosing or recommending an option (Planner), explaining (Explainer), deciding when to run (the orchestrator, L5), saving anything, any custom change beyond the four forms (a later idea), and the live AI (not connected yet).

## Further Notes

The standard scenario set (benchmark ±0.25 and ±0.50 points, income -20%, EMI +10%) is now a decided default (S2).
