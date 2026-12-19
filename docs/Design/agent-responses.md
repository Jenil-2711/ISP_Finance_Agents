# Agent responses

Sample alerts, explanations and warnings, so the screens and the agents speak with one voice. Two kinds of text appear here:

- **Quoted from the code or repository** (marked *code* or *repo*): wording that exists in `src/loanpilot/` or the wireframe source.
- **Built from tool results** (marked *tool result*): a layout of figures the engine returned for a demo case, taken from [demo-cases-results.md](../demo-cases-results.md). The Explainer agent is not built yet, so the exact sentences it will write are not fixed; the rule is that every number in them must be exactly the engine's figure.

## Rules every response follows

- Plain words, no jargon; the glossary terms in [GLOSSARY.md](../../GLOSSARY.md) are used as defined.
- Every number is exactly as the engine gave it: no rounding, no new figures, no numbers written as words. Otherwise the number check rejects the text.
- Assumptions are stated (floating rates held at today's benchmark; the expected return and whether it is before or after tax).
- Never "guaranteed", never "you must"; the answer is advice and the borrower decides.
- The Refinance answer is exactly one of **Switch**, **Stay**, **Negotiate**, **Wait**.

## Standard sentences (repo)

| Situation | Sentence |
|---|---|
| Missing value | "I need {the missing value} before I can go on. I cannot go on without it. Please give it; I never assume it, not even zero." |
| Hand-over | "I stopped and need you to take over. What stopped me: … What I need: …" |
| Estimate | "Estimate. Confirm with your bank before you act. Not financial advice." |
| Floating assumption | "Floating rates stay at today's benchmark for the rest of the loan." |
| Teaser | "The cheapest offer is a teaser: low rate, higher fees. Ranked by total cost over the whole loan." |
| Footer | "LoanPilot is an educational project, not financial advice. All data is made up. Your name, PAN and account numbers are hidden before any AI reads your papers. The AI suggests; you decide. Mode: demo reader / live AI." |

## Alerts (tool result)

**A refinance that pays (DC01, loan LN00001).** The scan found offer OF0211 at 8.35% against the current 9.40%, flagged as a teaser. Figures returned: switching cost ₹49,700 (processing fee ₹15,000.00, other charges ₹32,000.00, GST ₹2,700.00, no foreclosure charge); old EMI ₹47,245.46, new EMI ₹43,770.46, first-month saving ₹3,475.00; break-even in month 15, 226 months before the loan ends; total saving ₹7,91,344.70. The margin check passed. Assumption: floating rates stay at today's benchmark for the rest of both loans.

**A refinance that does not pay (DC02, loan LN00002).** The scan returned no candidates: "only 11 months left; refinancing rarely pays this late". The answer is Stay.

**A rate hike stretched the tenure (DC05, loan LN00005).** The EMI is unchanged at ₹31,361.24. Months left at the current period's rate: 162. Projected months left after the next reset (18 Feb 2027, to 8.95%): 171. The loan was sanctioned for 180 months.

## Explanations (tool result)

**Bonus: prepay or invest (DC04, loan LN00004).** The tool first refuses: it needs the return the person expects, and whether it is before or after tax. After the person gives 8% before tax, for ₹3,00,000: months saved 26, interest saved ₹6,65,941.86; prepay value ₹10,54,734.49 against invest value ₹9,85,506.40. The person decides.

**Which loan to pay first (DC07, borrower B0007, ₹1,00,000).** Ranked by yearly return after charges: LN00009 (personal, 20.45%) 16.86% with charge ₹3,966.19; LN00008 8.73%; LN00007 8.64%. The personal loan goes first.

**A teaser comes out cheapest (DC06).** For ₹42,59,639.18 over 200 months, OF0211 at 8.35%: total cost ₹79,52,240.79 against ₹79,90,287.68 for OF0120 at 8.45% (EMI ₹39,512.71 against ₹39,768.48). It is flagged as a teaser with its fee, and the discount depends on the teaser's terms (decision D-038).

## Warnings

| Warning | Text or fields | Source |
|---|---|---|
| A prepayment charge applies (DC03, loan LN00003) | Prepaying ₹1,00,000 carries a charge of ₹3,966.19 (3.5% plus 18% GST, taken out of the ₹1,00,000); extra cost shown on both options | tool result |
| Contract breaks the rules (DC08, loan LN00010) | Contract charges of 3.5% and a 6-month lock-in break rule R5; the allowed charge is 0% and no lock-in ("NBFC-ML, sanctioned up to Rs 50 lakh: no charges") | tool result |
| GST status | R8 is shown as "secondary sources only" whenever it changes an answer | repo |
| Lock-in blocks a switch | Verdict Wait, with the lock-in end date | repo |
| Fewer than 12 months left | Not scanned for a better offer | repo |

## Asking for missing information (code)

The reader lists what it needs and why:

> I need these from you before I can go on:
> - {field label}: {why it is needed}

If the borrower insists on carrying on:

> I can't go on without {names}. Carrying on with incomplete information would give you a false and misleading answer. If I filled the gap with a guess, even a zero, every figure after it would look exact and still be wrong: it could show a saving that does not exist, or hide a charge you would pay. A wrong number that looks certain is worse than no number, because you would make a money decision on it. Please give me the missing information, and I will carry on straight away.

A tool asking for a value only the person can give (the lender's fee to move an MCLR loan to repo-linked pricing):

> check_same_lender_repricing failed: I need the fee your lender charges to move this loan to repo-linked pricing before I can go on. It is not in the data. Please ask the person; never assume it, not even zero.

## Stops and refusals (code)

| Situation | Message |
|---|---|
| Not a loan document | "this does not look like a loan document" (what I need: "upload your sanction letter") |
| Two loans in one file | "this file holds more than one loan, and version 1 reads one loan at a time" (what I need: "upload one letter per loan") |
| Amount, rate or tenure missing | "the letter does not state {labels}" (what I need: "the missing values from your paper: …") |
| Hidden instruction in a document | "the document was blocked: {reasons}" |
| Hidden instruction in a tool result or a field | The text is replaced by `[removed: text aimed at the AI]` and logged |
| Proof sentence not in the letter | Field becomes uncertain: "the proof sentence was not found in the letter, so please check this value yourself" |
| Proof sentence does not show the value | Field becomes uncertain: "the proof sentence does not clearly show this value, so please check it yourself" |
| Model unreachable | "the AI model could not be used" (what I need: "check the API key and try again") |
| Cost cap reached | "the cost cap was reached" (what I need: "raise the cap or continue by hand") |
| Agent did not finish in time | "the agent did not finish within {n} steps" |
| Impossible tool result | "{tool} returned an impossible result: … Do not use it; hand over to a person." |
| Unverified proposal approved | "the numbers in this proposal were not verified against the engine, so it cannot be approved or changed to one of its options; it can only be rejected" |
| Rejection without a reason | "a rejection needs a reason" |

## Hand-over note format (code)

> I stopped and need you to take over. You asked: {question}. Done so far: {steps or "nothing yet"}. What stopped me: {reason} ({failed step}). What I need: {what is needed}.

Everything in a hand-over is masked first, so a hand-over can never fail on personal data.
