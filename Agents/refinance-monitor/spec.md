# Spec: Refinance Monitor (agent 2), version 1

Status: built 18 Dec 2026 (grilled and prototyped first, as the Document Reader was)
Vocabulary: see `GLOSSARY.md` (Verdict, Switching cost, Break-even month, Margin check, Teaser offer). Decisions: `docs/adr/0001-never-assume-a-missing-value.md`, D-038 (DC06), D-039 (routing), D-044, D-045 (below).
Role card: [role-card.md](role-card.md). Skills: 15, 16, 17, 18, 19, 20 (watching), 32 to 36 (refinancing).
Prototype: `Agents/refinance-monitor/prototype/` (version A, "verdict first", was chosen).

## Problem Statement

A borrower is told "you could save by switching", or is not told, and cannot tell whether the saving is real: switching costs money (fees, charges, GST), a lock-in may forbid it, a "teaser" rate may look cheapest but rest on terms that end, and for some loans simply asking the current lender to reprice is cheaper. If an AI is allowed to say which of these applies, it can say Switch where the engine's checks say no, or hide a teaser. If it fills in the fee the borrower's own lender charges, the comparison is built on a guess.

## Solution

The **Refinance Monitor** finds out what changed (a rate move, an income change, a bonus, a better offer) and, for a refinance question about one loan, gathers the engine's evidence and records the **Verdict**: Switch, Stay, Negotiate or Wait. **Code derives the verdict from the engine's own results**; the AI chooses which tools to call and asks to record a verdict, and only the engine's is accepted, only once the evidence is in. Every sentence the person reads is the engine's text or a fixed sentence, and every Switch is shown as an estimate to confirm with the bank. The Monitor never applies for or moves a loan.

## User Stories

1. As a borrower, I want to be told what changed for me (a rate move, an income change, a bonus) in plain engine facts, and which of my loans it reaches.
2. As a borrower, I want to know when my floating loan next resets and to what rate.
3. As a borrower, I want one clear verdict for a loan: Switch, Stay, Negotiate or Wait, with the engine's reason.
4. As a borrower, I want Switch only when the engine's break-even and margin checks pass, with the break-even month, the switching-cost lines and the saving.
5. As a borrower, I want Stay when nothing passes, with the engine's reason (too little time left, no lower-rate offer passes).
6. As a borrower, I want Wait, and the date it ends, when my loan is in its lock-in.
7. As a borrower with an MCLR loan, I want Negotiate when asking my own lender to reprice saves nearly as much as switching, because it avoids the transfer fees.
8. As a borrower, I want to be asked for the fee my lender charges and never have one assumed, and still see the transfer answer, marked incomplete, meanwhile.
9. As a borrower, I want a teaser offer named when it is the cheapest on total cost, flagged, with its fee and a warning that its discount rests on its terms (DC06).
10. As a borrower, I want every Switch shown as an estimate to confirm with the bank.
11. As a borrower, I want to be told to ask my current lender to match an offer before I switch.
12. As a borrower, I want the Monitor to look only at my own loans, and my name never to reach the AI or a hand-over note.
13. As the Planner, I want the verdict, the engine's figures and the raw results as data.
14. As the project team, I want every open loan's verdict checked against an independent check, so that we know the code around the AI holds.

## Implementation Decisions

- **Highest seam:** `start_monitor(...)` returns a `MonitorSession`; `session.run(run_id)` returns a `MonitorOutcome`; `session.run_or_hand_over(...)` saves a checkpoint and a hand-over note on any stop. The model sits behind the swappable client, so the whole agent is tested offline.
- **The verdict is derived by code** (`verdict.py`, grilling M2): Wait only for a lock-in still running (M5); otherwise Negotiate if asking the current lender passes the margin check and saves at least 90% of the best transfer's saving, both after their own cost (M3 as clarified by the review; the rule and its 90% are in the engine, `prefer_same_lender` and `saving_after_cost`, a proposed value like D-023's others); otherwise Switch if a transfer passes the margin check; otherwise Stay. The AI cannot record another verdict.
- **Evidence first:** a verdict is recorded only after `scan_better_offers` and `check_rules` for the loan, `check_same_lender_repricing` for an MCLR loan (or the fee asked for), and `compare_loan_offers` when offers were checked and none passed, so that a teaser is not missed.
- **The fee (M6, ADR 0001):** a value only the person can give. The tool refuses; the outcome lists the need; the verdict is still recorded from the offer scan and marked **incomplete**.
- **DC06 (M4, D-038):** Stay, naming the teaser: cheapest on total cost, flagged, its fee shown, its discount resting on the teaser's terms, and switching failing the margin check.
- **No AI words (M7, D-044):** the "what changed" lines, the reasons, the teaser note and the estimate note are the engine's text or fixed sentences, built by code.
- **Tools:** exactly the eleven on the role card (the ten read-only ones plus `record_verdict`). The AI may only use the date window in the request (both ends), the loan's own figures for `compare_loan_offers` (balance transfer), the monthly saving the offer scan returned and the person's own declined saving for the alert check, and the same-lender check only for the request's MCLR loan; it may not choose how many changes are listed; another borrower's loan is refused. A result the output gate refuses is never evidence.
- **Events (M1):** a rate change, a new offer, an income change, a bonus, a borrower's question; one case at a time. A rate change or an income change or a bonus needs its date window; a new offer or a question needs its loan.
- **Stops:** a failed or refused tool is recorded and the rest carry on; an engine hand-over signal, the cost cap, nothing looked up, or no verdict for the loan in question ends in a hand-over with a checkpoint; a missing fee stops and asks.

## Testing Decisions

- Tests check outside behaviour on the fake client: DC01 (Switch, break-even month 15), DC02 (Stay), DC06 (Stay and the teaser named), a lock-in (Wait with the date), a missing fee (asks, incomplete), a rate change and a bonus (what changed), the guards, the stops, and the verdict derivation on made-up engine results (Negotiate cannot be produced from dataset v1: no MCLR loan's repricing passes the margin check, even with a fee of zero).
- Accuracy: every open loan, the agent's verdict against an independent check ([reports/accuracy-report.md](reports/accuracy-report.md)); a sample runs in the test suite. Its scope is stated honestly.
- Review: [reports/review.md](reports/review.md). Every enforcement rule was broken on purpose (25 mutations) and a test failed each time.

## Out of Scope

Applying for or moving a loan, choosing among the Planner's options, explaining in plain language (Explainer, 4.5), the batch run over all borrowers (plan 7.9, reuses this agent), real lender data, and the live AI (not connected yet).

## Further Notes

Only 22 of 1,483 open loans have a transfer that passes the checks; 278 are in a lock-in; the 129 MCLR loans need the person's fee before the Negotiate check can run.
