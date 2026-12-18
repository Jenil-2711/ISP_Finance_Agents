# Spec: Planner (agent 4), version 1

Status: done (built 18 Dec 2026, changed after the grilling and the independent review the same day)
Vocabulary: see `GLOSSARY.md`. Decisions: `docs/adr/0001-never-assume-a-missing-value.md`, D-039 (routing), D-043, D-044 (below).
Role card: [role-card.md](role-card.md). Skills: 14 (recommend a plan), 28 (choose what comes next), 49 (which loan first).
Prototype: `Agents/planner/prototype/` (version A, "recommendation first", was chosen).

## Problem Statement

After the Scenario agent has priced the options, the borrower needs one clear proposal: which option, and why. If an AI is free to pick, it can pick an option that was never priced, one the engine marks as a strain on the borrower's budget, or one that merely sounds good, and it can quote figures that are close to the engine's but not the engine's. The borrower then decides on a plan that LoanPilot cannot stand behind.

## Solution

The **Planner** is given the decisions the borrower can make (each with options the **Calculation engine** has priced). Code ranks each decision's options under the borrower's goal and works out which are flagged or close. The AI recommends one option per decision, by id, and gives short reasons; code accepts only the engine's first choice among the options the engine does not flag, and only reasons whose figures are the engine's. The AI also says what comes next (the route). The Planner proposes; the person decides.

## User Stories

1. As a borrower, I want one recommended option for each decision, so that I know what LoanPilot would do.
2. As a borrower, I want the recommendation to be one of the options that was priced, so that nothing unpriced is proposed.
3. As a borrower, I want the engine's exact figures shown beside the reasons, and the reasons themselves to contain no numbers, so that nothing is rounded, made up or attached to the wrong option.
4. As a borrower, I want an option the engine marks "stretched" or "not affordable" never recommended, so that I am not steered into a strain on my budget.
5. As a borrower, I want to be told when no option is affordable, and have a person take over, so that I am not given a bad plan.
6. As a borrower, I want my goal (lowest total cost, lowest EMI, or finish sooner) respected, and to be told when I gave none and the lowest total cost was used.
7. As a borrower, I want two options that cost within ₹1,000 of each other shown as equal, so that I choose between them.
8. As a borrower with several loans, I want to know which to pay down first, and have the 20.45% personal loan come first in DC07, so that I save the most.
9. As a borrower, I want a prepayment charge shown in the option it applies to (DC03), so that a prepayment that costs more than it seems is visible.
10. As a borrower, I want a contract charge the rules may not allow flagged for me (DC08), without being told it is a legal finding.
11. As a borrower, I want to be asked for an amount if I have not given one, and never have one picked for me.
12. As a borrower, I want to see what would change the recommendation, so that I know how firm it is.
13. As the Explainer, I want the recommendation, the reasons, the engine's raw results and the assumptions as data.
14. As the project team, I want the Planner able to recommend only the engine's first choice on every loan, so that we know the code around the AI holds.

## Implementation Decisions

- **Highest seam:** `start_planner(...)` returns a `PlannerSession`; `session.run(run_id)` returns a `PlannerOutcome`; `session.run_or_hand_over(...)` saves a checkpoint and a hand-over note on any stop. The model sits behind the swappable client, so the whole agent is tested offline.
- **A decision is a real choice** (`ranking.py`): the options after a rate change, after a part-prepayment (including "no prepayment"), after an income rise (one per loan), the choice between keeping every EMI and stretching every loan after an income drop, and which loan to pay down first. The standard scenario rows ("benchmark +0.50 points") are stress tests, not choices, and are never a decision.
- **The engine's ranking is authoritative (D-043).** Lowest total cost (interest over the rest of the loan plus charges paid now, the engine's `Option.total`) is the default; lowest EMI and finish sooner are the other goals (skill 14). For the loan order and the income drop the engine's own order is used. The AI may recommend only the first choice; any other option is refused with the reason, and the agent may instead choose the handover step. This follows the plan's check: "for each demo case the recommendation matches the engine's own ranking".
- **Flagged options are never recommended:** both "stretched" and "not affordable" (the engine's own flag list). If a decision has no option left, the Planner hands over before calling the model.
- **Reasons are in words only (D-044).** Any digit, number word, fraction, percent sign or invisible character in a reason or in "what would change it" is refused when it is recorded, and the refusal comes back to the agent so it can try again. The engine's figures for the chosen option are shown by code beside the words. An independent review showed that no check on an AI's sentence is airtight; this removes the need for one.
- **Close options** (within ₹1,000 on total cost, skill 14) are worked out by code and shown as equal.
- **The route:** the Planner chooses the next step with `choose_next_step`; code accepts only what `workflow/routing.py` allows. Asking for more options ends as `wants_more_options`; choosing the handover step ends as a hand-over; never choosing a step leaves the outcome "not ready for the Explainer".
- **Tools:** exactly the seven on the role card (the five read-only ones plus the recording and route tools). Another borrower's loan is refused, and so are options the Scenario agent priced for someone else. The prepayment amount must be one the person named; if they named none the agent must ask (ADR 0001). The route tool accepts one choice: the Planner cannot walk the route past its own step.
- **Cash:** an option that prepays more than the borrower's liquid savings is marked "not affordable" by the engine, so it is never recommended; "no prepayment" always remains possible. A loan-order question for more than the savings hands over.
- **Rule flags:** breaches the rules engine finds (`find_breaches`) and rules not yet verified are attached to the outcome as flags for the person, not legal findings. The options themselves already use the charge the rules allow.
- Shared pieces (the guards and the event tap) live in `agents/common.py`, used by the Scenario agent too. A session runs once; a hand-over saves the decisions and what was recorded.

## Testing Decisions

- Tests check outside behaviour on the fake client: DC03, DC04, DC05, DC07 and DC08 end to end (Scenario scripted, then Planner scripted); the engine's ranking enforced; flagged options and "no option is affordable"; goals; reasons checked; income drop (keep, stretch, hand over) and rise; the route; the stops; the guards on the person's values. The expected answers come from separate oracle code in the tests. Mutation check: breaking each enforcement rule on purpose made a test fail every time. Review: [reports/review.md](reports/review.md).
- Accuracy: every open loan, every option a scripted model tries to recommend ([reports/accuracy-report.md](reports/accuracy-report.md)); a sample runs in the normal test suite.

## Out of Scope

DC01, DC02 and DC06 (refinance cases: the options come from the Refinance Monitor, plan item 4.4, and the verdicts Negotiate and Wait are the Monitor's), explaining (Explainer), running the route (the orchestrator, L5), the live AI (not connected), and a goal other than the three in skill 14.

## Further Notes

Because the engine's first choice is enforced, the AI's judgement shows in the reasons (in words), what would change them, and the route. The loan-order decision always uses the engine's yearly-return ranking, whatever the goal (skill 49). Whether the live AI agrees with the engine's choice without being corrected is measured in plan item 4.6.
