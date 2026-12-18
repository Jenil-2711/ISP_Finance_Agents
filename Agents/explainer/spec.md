# Spec: Explainer (agent 5), version 1

Status: built 18 Dec 2026 (grilled and prototyped first, as the Document Reader was)
Vocabulary: see `GLOSSARY.md`. Decisions: `docs/adr/0001-never-assume-a-missing-value.md`, D-039 (routing), D-044, D-046 (below).
Role card: [role-card.md](role-card.md). Skills: 39 (explain the result), 40 (check the numbers).
Prototype: `Agents/explainer/prototype/` (version B, "answer card and figures", was chosen).

## Problem Statement

The person has to approve a proposal made of engine figures, the Planner's recommendation and the Monitor's verdict, and cannot read tables of figures. Someone has to put it in plain words. If an AI writes those words and the figures in them, a wrong figure looks exactly like a right one: a rounded amount, a made-up size, or a real figure attached to the wrong option. The earlier independent reviews showed that no check on an AI's sentence is airtight.

## Solution

The **Explainer** writes the explanation in plain words, but **it never writes a figure**. The AI writes sentences containing slots such as `{d1.rec.emi}`; code fills each slot with the engine's exact value, marks it as an engine figure and lists where it came from. Any digit or number word the AI types is refused. The answer comes first, each decision gets its own paragraph, and the estimate reminder, the assumptions, an incomplete answer's need and similar notes are fixed sentences added by code. If it cannot produce a good explanation, the person gets the engine's figures as a plain table instead. The Explainer never changes the proposal and never decides.

## User Stories

1. As a borrower, I want the answer in one plain sentence first, so that I know what LoanPilot proposes.
2. As a borrower, I want the figures that matter in the text, exactly as the engine gave them, so that I can trust them.
3. As a borrower, I want each figure marked as an engine figure, with where it came from, so that I can check it.
4. As a borrower, I want to be told what I give up with the proposal and what is not known, in everyday words.
5. As a borrower, I want an incomplete answer (the lender's fee not given) explained, and told plainly what is still needed.
6. As a borrower, I want a teaser offer named and warned about, as the Monitor found it.
7. As a borrower with several decisions, I want one explanation with a short paragraph for each.
8. As a borrower, I want an option's figure always shown with that option's name, so that I know what it belongs to.
9. As a borrower, I want the estimate reminder, the assumptions and "you decide" on every explanation.
10. As a borrower, I want no promise ("guaranteed") and no pressure ("you must"), and no financial, tax or legal advice.
11. As a borrower, I want, if no good explanation could be written, the engine's figures as a plain table, so that I am never left with nothing or with a bad text.
12. As the project team, I want every figure shown on every open loan to equal the engine's, and every corrupted text refused, so that we know the code holds.

## Implementation Decisions

- **Highest seam:** `start_explainer(client, planner_outcome, monitor_outcome, ...)` returns an `ExplainerSession`; `session.run(run_id)` returns an `ExplainerOutcome`; `run_or_hand_over` saves a checkpoint and returns the figures table on any stop. The Explainer has no tools; the model sits behind the swappable client.
- **Slots, not figures (grilling E1, D-046):** `slots.py` builds a catalogue from the Planner's and Monitor's results: `d1.rec.*` (the recommended option), `d1.base.*` (the engine's "change nothing" option), `d1.alt1.*`, `d1.left1.*`, `d1.close.label`, and `v1.*` for a verdict. Money is only formatted (Indian digit grouping). The AI is shown the values (E5) so it can say truthfully whether a payment is higher; it can only write them through a slot.
- **The check (`explainer.py`):** one tagged paragraph per decision (`[d1]`, `[v1]`); only the paragraph's own slots; the answer slot is required; no digit, number word (including quantity words such as "couple" and "decade"), fraction, percent sign, Roman numeral or letter outside plain English; no forbidden phrase (E7, with spacing and hyphen variants); plain text only, no web address; no two slots glued together. **Which option a figure belongs to must be clear from its own sentence:** an alternative's figures only in a sentence that names it, and a sentence that names an alternative may not use the recommended option's figures unless it names that too; an offer's figures need the offer's name in the paragraph. A refusal returns the reasons and the AI writes again, **three tries** (E8).
- **The second check:** the AI's finished paragraphs go through skill 40's `verify_numbers`, with the allowed numbers taken from the slots and from the engine's own texts. The fixed sentences (the Planner's rule notes, the estimate note, the assumptions) are code and engine text, not the AI's words, so they are not checked here (the review found that checking them made every loan with a rule-breach note unexplainable).
- **Marks and sources (E6):** numbers, dates and percentages, and any engine text that contains a number (the Monitor's reasons and teaser note), are numbered figures marked "✓ engine", with a source list; option names and other engine texts are plain terms. Money is shown with Indian grouping and dates as "5 November 2036"; both are formatting only, and money is never rounded.
- **Fixed sentences (code):** the estimate note and "The AI suggests; you decide.", the assumptions (the Scenario agent's and the Monitor's own; a Stay or a Wait gets the floating-rate sentence), the incomplete answer's need (naming the loan), every close option within ₹1,000 (the Planner's), the engine's caveat on the recommended option, the goal note (only when the decision was ranked by the person's goal) and the rule flags.
- **The Planner's own reasons** are an AI's words: before they reach the model or the figures table they are screened for forbidden phrases, markup, web addresses, hidden instructions and numbers.
- **Several decisions (E10):** one explanation, a paragraph for each, the answer first. **An incomplete answer (E9)** is explained, with the need stated by a fixed sentence.
- **Hand-over (E4):** three refused tries, the AI unreachable or the cost cap give a hand-over with a checkpoint and the engine's figures and reasons as a plain table, no prose (each loan's figures in an income-drop plan, the lock-in date and the teaser note are kept). The cost spent on the tries is recorded.
- **No word limit (E3):** a technical cap on one paragraph (1,500 characters) and on the model's output remains, for cost.

## Testing Decisions

- Tests check outside behaviour on the fake client: DC05 (Planner), DC01, DC06, a lock-in and an incomplete answer (Monitor), several decisions, the loan-order and income-drop decisions, the retry loop and the hand-over, the 18 ways round the old check and the forbidden phrases, the slot rules, the fixed sentences, personal data. Every enforcement rule was broken on purpose (31 mutations) and a test failed each time.
- Accuracy: every open loan (rate-change and prepayment decisions, the real rule notes, the Monitor's verdict) and every borrower (the loan order and an income drop); every figure of the recommended option parsed back and compared with the engine; every kind of corrupted text refused for the reason it causes ([reports/accuracy-report.md](reports/accuracy-report.md)); a sample runs in the test suite. Its scope is stated honestly.
- Review: [reports/review.md](reports/review.md).

## Out of Scope

Choosing or changing a recommendation, any calculation, advice beyond the figures, languages other than English, explaining letters (the Document Reader's own screen), saving anything, the live AI.

## Further Notes

**No code can fully check that the AI's words are true:** calling a worse option the better one, saying a payment is lower when it is higher, or swapping "old" and "new" (the review showed "your old EMI is {rec.emi}, falling to {base.emi}" passes every check). The slot values are shown to the AI, an option's figures must sit in a sentence that names it, the gross and net savings are separate slots with their meanings stated, and the Planner's and Monitor's own reasons are given as context; the rest is for the live-AI measurements (plan item 4.6). A Planner outcome and a Monitor outcome for different borrowers are not cross-checked here: the orchestrator (L5) pairs them.
