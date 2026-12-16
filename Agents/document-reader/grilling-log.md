# Grilling log: how the Document Reader's design was decided

The first step of the spec-driven procedure is the "grill": questions asked one by one, each with a suggested answer, until the design is clear. This is the record of that conversation (15 Dec 2026). The agreed words went into [GLOSSARY.md](../../GLOSSARY.md); the spec is in [spec.md](spec.md).

Marks: **Yes** = suggestion accepted. **Corrected** = the person changed the design.

## Round 1 (first draft assumed the Refinance Monitor was the first agent)

| Q | Topic | Answer |
|---|---|---|
| Q1 | Which agent first | **Corrected.** Not the Refinance Monitor. The first agent is the **Document Reader**: it works like a receptionist, taking in the paper so every later agent starts from clean, confirmed facts. |
| Q2 | Who reads the answer | Yes: the borrower, in plain words. |
| Q3 | What wakes the agent | Yes: benchmark change, new offer, borrower asks (kept for the Refinance Monitor). |
| Q4 | Who does what | Yes, with a refinement: **the AI suggests the best option and the person decides**; code sets the limits. |
| Q5 | The four verdicts (Switch, Stay, Negotiate, Wait) | Yes (kept for the Refinance Monitor). |
| Q6 | What counts as worth switching | Yes (the 12 Dec margin rule; kept for the Refinance Monitor). |
| Q7 | Teaser offers ranked by total cost | Yes. |
| Q8 | When data is missing | **Corrected.** If the maths needs a value that is not present, **stop and ask; never assume a value, never use zero.** This replaced the 12 Dec rule D-024 and became [ADR 0001](../../docs/adr/0001-never-assume-a-missing-value.md). |
| Q9 | Out of scope for version 1 | Yes. |

## Round 2 (the Document Reader)

| Q | Topic | Answer |
|---|---|---|
| Q10 | Where the papers come from: one text-based sanction-letter PDF at a time; scanned images later | Yes. |
| Q11 | The 16 fields it reads out | Yes. |
| Q12 | Every value comes with the sentence or cell it came from | Yes. |
| Q13 | Each field is found, uncertain or missing; nothing is inferred | Yes. |
| Q14 | When it must stop and hand over (not a loan paper, unreadable, amount/rate/tenure missing, hidden instructions) | Yes. |
| Q15 | Missing information: stop, list what is needed, never continue; record as a decision superseding D-024 | Yes. |
| Q16 | The confirmation step: see every field with proof, edit, re-check after every edit, confirm only when valid | Yes. |
| Q17 | What it may never do: calculate, recommend, see personal data | Yes. |
| Q18 | How we know it is right: sample letters plus difficult letters | Yes (the data holds 60 letters, not 58: later corrected). |
| Q19 | Out of scope for version 1 | Yes. |

## What the grilling changed

- The first agent changed from Refinance Monitor to Document Reader (Q1).
- The "never assume a missing value" rule replaced D-024 (Q8, Q15) and changed engine code, which now stops and asks (ADR 0001).
- After the grilling the prototype step produced three screen versions; the person chose **version B** (see [prototype/](prototype/)).
