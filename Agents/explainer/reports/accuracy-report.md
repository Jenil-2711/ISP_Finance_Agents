# Explainer: accuracy report

Measured with a scripted stand-in for the AI (the live AI is not connected yet), so this tests the code around the model: the slots, the filling, the check and the refusals.

- Cases: **1483** open loans (every loan with a balance in dataset v1), each with the Planner's rate-change decision and a prepayment decision where the rules allow one, the loan's real rule notes, and the Monitor's verdict; and **1000** borrowers, each with the loan order and an income drop of a fifth
- Explanations written and accepted: **2476** (**5905** paragraphs, **21302** figures shown); loans whose explanation carries the Planner's rule-breach notes: **20**
- Each figure of a recommended option was parsed back to a number (or date) and compared with the engine's own value for it
- Cases with nothing to explain (the engine flags every option, so the Planner would hand over): **7**
- Corrupted texts tried (a digit, a number word, a percent sign, a made-up slot, no answer, a forbidden phrase, markup, no tag, a web address, glued slots): **2967**; each had to be refused **for the reason that corruption causes**
- Problems: **0**
- Result: **every figure equals the engine's, and every corrupted text was refused for the right reason**

Scope, honestly: the scripted text is written with slots by design, so this proves that the code fills the right engine value into every slot, that the fixed sentences (including the rule-breach notes) do not trip the check, and that every corrupted text it was shown is refused. It cannot show that a live AI will choose the right slot for a sentence or that its wording is true: no code can fully check that the AI's words are true (calling a worse option the better one, a swapped old and new EMI, a wrong direction word such as 'higher' or 'sooner'). The slot values are shown to the AI, an option's figures must sit in a sentence that names it, and the Planner's and Monitor's own reasons are given as context; the rest is for the live-AI measurements (plan item 4.6).


Rebuild: `python -m loanpilot.agents.explainer.explainer_eval`.
