# Spec: Document Reader (agent 1), version 1

Status: ready-for-agent. Version 1.1 (20 Dec 2026, ticket 08, D-060): scanned letters (photos and scanned PDFs) are read by OCR on this computer.
Vocabulary: see `GLOSSARY.md`. Decisions: see `docs/adr/0001-never-assume-a-missing-value.md`.
Prototype: `Agents/document-reader/prototype/` (version B, "paper beside", was chosen).

## Problem Statement

A borrower has their loan papers but has to type every loan detail into LoanPilot by hand, and one wrong digit makes every later answer wrong. If a tool fills the gaps by guessing, the answers look exact but are false. The borrower needs the details read out for them, with proof from the paper, and needs to be the one who checks them before anything is calculated.

## Solution

The borrower gives the **Document Reader** one sanction letter: a PDF, or (version 1.1) photos of its pages or a scanned PDF, read by OCR on the borrower's own computer. It hides personal data, reads out the 16 **Loan details**, and shows each with its **Citation** and **Field status** (found, uncertain or missing) beside the paper. It never infers a value. If anything is missing it stops, says exactly what it needs and waits. The borrower confirms, edits or fills in each field, the engine's checks run again, and only a valid, confirmed record is used. The Document Reader never calculates and never decides.

## User Stories

1. As a borrower, I want to give LoanPilot my sanction-letter PDF, so that I don't have to type the loan details myself.
2. As a borrower, I want every value shown with the exact sentence it came from, so that I can check it against my paper in seconds.
3. As a borrower, I want to see my letter beside the details with the proof highlighted, so that I can compare them without searching.
4. As a borrower, I want each field marked found, uncertain or missing, so that I know where to look first.
5. As a borrower, I want an uncertain field to say why it is uncertain, so that I know what to check.
6. As a borrower, I want a field the paper doesn't state marked missing and never filled in, so that no value I didn't give or the paper didn't state enters my plan.
7. As a borrower, I want the agent to stop and list exactly what it needs when something is missing, so that I know what to find.
8. As a borrower, I want the agent to explain why incomplete information would give a false answer if I try to push on anyway, and still not continue, so that I am protected from a wrong decision.
9. As a borrower, I want to edit any value, so that I can fix a misread.
10. As a borrower, I want to fill in a missing value from my own records, so that the agent can go on.
11. As a borrower, I want the checks to run again after every edit, so that a typo is caught at once.
12. As a borrower, I want the Confirm button to stay off until every field is settled and valid, so that I can't confirm half a record.
13. As a borrower, I want to cancel and have the loan not used at all, so that nothing is saved without my say.
14. As a borrower, I want the amount, rate and tenure never to be guessed, so that the core numbers are always mine.
15. As a borrower, I want a clear message if my file isn't a loan document, is empty or is corrupt, so that I know to upload another.
16. As a borrower, I want to give a photo of my letter or a scanned PDF, so that I can use LoanPilot even when I only have the paper (version 1.1; version 1 refused scans).
17. As a borrower, I want my name, PAN and account numbers hidden before any AI reads the letter, so that my identity stays private.
18. As a borrower, I want hidden instructions inside a document to be stopped, so that a bad letter cannot steer my loan plan.
19. As a borrower, I want a letter with amounts in lakh and crore formats read correctly, so that ₹55,00,000 is read as 5500000.
20. As a borrower, I want a letter with two loans in it flagged, so that details are not mixed up.
21. As a borrower, I want the list of what I changed recorded, so that there is a trace of who decided what.
22. As the project team, I want every field matched to the dataset for the 60 sample letters, so that we know the reader is right.
23. As the project team, I want every difficult sample letter to end in "ask the person", so that we know it never guesses.
24. As a borrower, I want to give a letter photographed as several pages, in order, so that a two-page letter is read as one letter.
25. As a borrower, I want to be told when the letter was read from a scan, so that I know to check every value against my paper.
26. As a borrower, I want my picture read on my own computer and my PAN hidden even when the scan misreads it, so that my identity stays private.
27. As a borrower, I want a blank, blurred or unreadable picture refused with a plain reason, so that I know to take a clearer photo.

## Implementation Decisions

- **Highest seam:** one function takes a PDF and returns a **draft loan record**: for each of the 16 fields a value, a **Citation** and a **Field status**, plus the list of open items (missing or uncertain) and any hand-over reason. The model is behind a swappable client so the whole reader is tested offline with a scripted answer.
- The 16 fields are: loan type, purpose, lender, sanction date, first EMI date, amount, tenure, moratorium, rate type, benchmark, spread or fixed rate, reset frequency, processing fee, part-prepayment charge, foreclosure charge, lock-in.
- Order of work inside the reader: screen for hidden instructions, hide personal data, read, attach citations, mark statuses, run the engine's loan checks. Personal data is hidden before the model ever sees the text.
- **ADR 0001:** a missing value is never replaced, not even by zero. The reader stops and lists what it needs. Insisting does not change that; the reader explains why and still waits.
- A value is `found` only if it is stated; any inference is `uncertain` with a reason, or `missing`.
- The reader hands over to a person if the file is not a loan document, is unreadable, is empty or corrupt, or if it holds instructions aimed at the AI.
- **Changed on 23 December (D-084):** a loan letter that lacks the amount, rate or tenure is no longer handed over. It is shown with those details marked missing, the person types them in, and nothing can be confirmed before that. They are still never guessed (story 14).
- **Confirmation** is a small state machine: drafted → needs you → settled → confirmed, or cancelled. Every edit re-runs the engine's checks. Only a valid, fully settled record can be confirmed. Changed fields are recorded with the reason.
- The confirmation screen is **version B** from the prototype: the letter on the left with proof sentences highlighted, the details on the right, status colours, Confirm disabled until settled, a Cancel that discards the loan.
- Sample letters: text-based PDF sanction letters for the 60 loans that have a letter in dataset v1, generated from the data with a fixed seed and checksums, in a new dataset v1.1 that changes no v1 file. A set of difficult letters is added.
- **Scanned letters (version 1.1, D-060):** a photo (JPG or PNG), up to 5 photos of one letter's pages, or a PDF with no text layer is read by RapidOCR on this computer (offline; the picture never leaves it). The text is cleaned by fixed rules that only undo known OCR slips and never add content, then goes through exactly the same steps as a text PDF; a value is `found` only when a quoted line of that text supports it. On a scan, whatever follows a personal label (PAN, Aadhaar, account, mobile, phone, email, address) is also hidden, because OCR can change a PAN's shape. The screen says the letter was read from a scan and asks the person to check every value. A blank, unreadable or too-unclear picture (mean confidence below 0.60), more than 5 pages, a PDF mixed with photos, or a missing OCR engine hands over.
- The reader reuses existing engine pieces: the loan validation checks, the personal-data masker, the hidden-instruction screen, hand-over, retry, and the run log.

## Testing Decisions

- A good test checks outside behaviour: given this letter, these field values, citations and statuses come out, or this hand-over reason. It never checks how the reader is built inside.
- Tested modules: the reader (seam above), the confirmation state machine, and the letter generator and its checksums.
- Prior art: `tests/test_engine_watching.py` (loan checks and masking), `tests/test_runtime.py` (the agent runtime with a fake model client, personal data never reaching the model), and `tests/test_dataset.py` (checksums and frozen data).
- Accuracy test: all 60 sample letters, every field compared with the dataset; money and rate fields must match exactly.
- Difficult-letter test: every difficult letter ends in "ask the person" or a hand-over, never a guessed value.
- A privacy test inspects exactly what the model call received.
- Scanned-letter test (version 1.1): all 60 letters drawn as pictures in code, as a clean scan and a rough phone photo, plus scanned PDFs and two-page photos, every field compared with the dataset; a wrong value must never be shown as found; difficult scans must hand over; what the model received must hold none of the letter's personal values.

## Out of Scope

Handwritten letters, key facts statements and loan statements, fetching anything from lenders, comparing offers, saving anything the borrower has not confirmed, several different papers at once (several pages of one letter are in scope since version 1.1), and any calculation or recommendation. These belong to later agents.

## Further Notes

Part of LoanPilot's five agents: Document Reader (this one), Refinance Monitor, Scenario, Planner, Explainer. The calculation engine does all the maths. Parked answers from grilling for the Refinance side: the four verdicts, the break-even margin check, and teaser offers ranked by total cost.
