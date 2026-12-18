# Grilling log: how the Explainer's design was decided

The first step of the spec-driven procedure is the "grill": questions asked one by one, each with a suggested answer, until the design is clear. This is the record of that conversation (18 Dec 2026), held **before** any code was written. The agreed words are in [GLOSSARY.md](../../GLOSSARY.md); the spec is in [spec.md](spec.md).

Marks: **Yes** = suggestion accepted. **Corrected** = the person changed the design.

| Q | Topic | Answer |
|---|---|---|
| E1 | How figures get into the Explainer's text. The role card relied on the number check (skill 40) to catch a wrong number, but the independent reviews of the Planner and Monitor had shown that no check on an AI's sentence is airtight | Yes: **the AI writes sentences with slots (for example `{rec.emi}`); code fills each slot with the engine's exact figure** and marks it as an engine figure. Any digit or number word the AI writes itself is refused. The number check (skill 40) still runs on the final text as a second check. Nothing numeric can come from the AI (D-044). *Corrected after the independent review: this removes made-up and rounded figures and most misplaced ones, but not every "real figure on the wrong claim": code can check which option a figure belongs to (an option's figures must sit in a sentence that names it), not whether a word such as "higher" or "old" is true.* |
| E2 | What it explains | Yes: the proposal the person is asked to approve: the Planner's recommendation(s) and the Monitor's verdict for the case (the Scenario agent's figures reach it through the Planner's options). Letters are confirmed on the Document Reader's own screen and are not explained. |
| E3 | Shape and length: the answer first, key figures with their source, what each option costs, assumptions, what the person decides, short sentences, the estimate reminder; at most 200 words; English only | **Corrected.** The shape and English only are kept, but **no word limit**. (A technical cap on the model's output size remains, for cost.) |
| E4 | What the person sees when it cannot explain (three failed checks, the AI unreachable, the cost cap) | Yes: **the engine's figures and reasons as a plain table, no prose**, with the standard hand-over note and the estimate reminder. |
| E5 | Can the AI see the figure values, or only the slot names | Yes: **it sees the values but may only write slots**, so that it can say whether a payment is higher or a loan ends sooner. |
| E6 | Sources | Yes: **every figure is marked "✓ engine" and a source list says where each came from** (the tool and the loan or offer, or the rule), built by code. |
| E7 | Words it may never use | Yes: **code refuses the phrases** ("guaranteed", "you must", "you should", "risk-free", "sure to", "definitely") the same way it refuses digits. The estimate note and "you decide" are fixed sentences added by code. |
| E8 | How many tries before it hands over: the role card and the route say three, skill 40's text said "once, then hand over" | Yes: **three.** Skill 40's text is corrected. |
| E9 | An incomplete answer (an MCLR loan whose fee the person has not given) | Yes: **it explains the transfer answer and says plainly what is still needed**, with a fixed sentence added by code. |
| E10 | Several decisions in one case | Yes: **one explanation per case, a short paragraph for each decision**, the answer first. |
| E11 | Out of scope: choosing or changing a recommendation, any calculation, advice beyond the figures, languages other than English, explaining letters, saving, the live AI; the standard sentences (Estimate, Floating assumption, Teaser, Footer) reused word for word, added by code | Yes. |

## What the grilling changed

- **Slots, not figures (E1).** The role card said the AI quotes figures and the number check catches mistakes. It is now the other way round: code puts the figures in, and the check is a second line of defence. This follows the Planner's rule (D-044) and removes made-up and rounded figures. It does not remove the whole class of "wrong or wrongly attached figure": see the correction under E1 and the review.
- **Skill 40's text** said "send back once, then hand over"; it now says three tries, as the role card and the route table do (E8).
- **The role card's "Never use numbers written as words"** becomes "the AI writes no number at all": digits and number words are both refused.
- After the grilling the prototype step produced three versions of the explanation panel (see [prototype/](prototype/)).
- **Found while building (before the review):** slots stop a made-up figure, not a real figure under the wrong option's name. A `base.` group (the engine's "change nothing" option) and a rule that an alternative's figure comes with its name were added.
- **Added after the review:** a sentence that names an alternative may not borrow the recommended option's figures; a separate `net_saving` slot beside the gross `total_saving`; engine texts that contain numbers are marked as engine figures too.
