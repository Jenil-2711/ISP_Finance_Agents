# Document Reader 1.1: scanned letters read by OCR

**Date:** 20 December 2026 (Day 10) · **Ticket:** [08](../tickets/08-scanned-letters.md) · **Decision:** D-060 in the [decisions log](../../../project-evolution/decisions.md) (supersedes D-034, "text-based PDFs only") · **Evolution entry:** [025](../../../project-evolution/025-scanned-letters-ocr.md) · **Status:** done

Until now the Document Reader read only PDFs with a text layer and politely refused a scan. Now the borrower can also give **a photo of the letter (JPG or PNG), up to 5 photos of its pages in order, or a scanned PDF**. The pictures are read by OCR **on this computer**, and then the letter goes through exactly the same steps as a text PDF.

## What is in this folder

| Path | What it is |
|---|---|
| [README.md](README.md) | This page: what was built, how it works, the decisions, the results, the bugs found and fixed |
| [accuracy-report.md](accuracy-report.md) | The full measurement: all 60 letters as clean scans and rough phone photos, scanned PDFs, two-page photos, privacy, difficult scans, and every field that was not found and right |
| [screenshots/](screenshots/) | The screen after reading two photos (laptop and phone), the rough-photo demo, and the hand-over for a blank picture |

## How it works

1. **Upload** (screen 9, `/upload`): one PDF or photo goes to `/api/read`; several photos go together to `/api/read-pages`. The screen says "Reading…" while it works (about 1.5 seconds a page).
2. **What kind of file:** `reader.letter_text` looks at the file itself. A PDF with text is read as before. A photo, several photos, or a PDF with no text (its page pictures) go to OCR.
3. **OCR on this computer** (`ocr.py`): RapidOCR, an offline engine whose models ship inside the package, reads each page. Small pictures are enlarged first. Boxes are put back into lines, top to bottom, left to right.
4. **Clean-up** (`ocr.clean`): fixed rules undo known OCR slips and never add content (examples below). A PAN, an IFSC, a reference such as SL0001 or an email address is never changed.
5. **Stop if unsure:** no readable text, a mean confidence below 0.60, a broken picture, more than 5 pages, a PDF mixed with photos or no OCR engine installed: the reader hands over with a plain reason and what it needs.
6. **Privacy:** names from the letter's header are hidden as before. On a scan, whatever follows a personal label (PAN, Aadhaar, account, mobile, phone, email, address) is hidden too, because OCR can change a PAN's shape (DFHLN0001B read as DFHLNOOO1B) and then the PAN pattern would miss it.
7. **The same rules as a PDF:** the AI (or the demo reader) reports each field with its quoted line; a value is **found** only if that line is really in the text and shows the value; otherwise it is uncertain or missing, never guessed (ADR 0001). The engine's loan checks run.
8. **The screen says it was a scan:** "Read from a scan (2 pages). The text on the left was read from your picture by OCR on this computer, so a digit or a word can be misread. Check every value against your paper before you confirm." Nothing is used until the borrower confirms.

Clean-up examples (all tested in `test_ocr.py`):

| OCR gave | Cleaned |
|---|---|
| `Rs..55,oo,0oo` | `Rs. 55,00,000` |
| `Rs.:7:10,000` · `Rs. 11, 165` · `Rs. 15;000` | `Rs. 7,10,000` · `Rs. 11,165` · `Rs. 15,000` |
| `10March2021` · `10'March:2021` · `5.April2021` | `10 March 2021` · `10 March 2021` · `5 April 2021` |
| `Tenure:300months` · `96.months` · `0.50%.of` | `Tenure:300 months` · `96 months` · `0.50% of` |
| `Purpose.of.loan` · `Lock-in'period` · `acc0unt` · `L0an` | `Purpose of loan` · `Lock-in period` · `account` · `Loan` |
| `SparrowSmall` · `DearRaviKumar,` · `Nopart-prepayment` | `Sparrow Small` · `Dear Ravi Kumar,` · `No part-prepayment` |
| `MCLR +: 1.85%` | `MCLR + 1.85%` |
| `PAN: DFHLN0001B` · `IFSC SBIN0001234` · `ravi.kumar@gmail.com` · `Rs. 5,000 300 months` | unchanged (never joined across a bare space) |

## Decisions (made with the owner)

| Question | Chosen | Why |
|---|---|---|
| Which OCR engine | **RapidOCR, on this computer** | Personal data stays hidden before any AI sees the letter. Claude vision would see the raw picture with the name and PAN; Tesseract needs a separate system install that could not be tested here |
| Which inputs | **Photos, scanned PDFs and several pages** | A letter is often two pages, photographed with a phone |
| How much to trust a scan | **The same rules as a PDF**, with a banner | Found only when a quoted line supports it; the banner asks the person to check every value |
| How much procedure | **Light**: spec 1.1, ticket 08, a decision, tests, an accuracy report | Faster, still traceable |

## Results

| Input | Letters | Read (not handed over) | Fields found and right | Wrong value shown as found |
|---|---|---|---|---|
| Clean scan (A4, 300 dpi) | 60 | 59 | 936 of 944 (99.2%) | **0** |
| Rough phone photo (tilted, blurry, speckled) | 60 | 60 | 957 of 960 (99.7%) | **0** |
| Scanned PDF | 10 | 10 | 159 of 160 | **0** |
| Two photos of one letter | 10 | 10 | 160 of 160 | **0** |

- **Privacy:** in 120 reads, the text sent to the AI held none of the letter's name, name parts, PAN or account number.
- **Difficult scans, all handed over:** a blank photo, random noise, a recipe, a hidden instruction to the AI, two loans in one scan, a broken JPEG, six pages, a PDF among photos.
- **Text PDFs unchanged:** 960 of 960 fields, 307 of 307 difficult letters.
- The one clean scan handed over (SL0040): the OCR missed its whole interest-rate line, so the rate was missing and the reader stopped, as it must.

## Bugs found and fixed while building it

| Found | What it caused | Fix |
|---|---|---|
| OCR misread a PAN (`0` as `O`) | The PAN pattern would miss it and **the PAN could reach the AI** | On a scan, values after personal labels are hidden too |
| OCR glued the name (`DearRaviKumar`) | Whole-word name masking would miss it | The clean-up splits a lower-case letter from a following capital |
| An amount split by a stray mark (`Rs.7:10,000`) | **A wrong amount (`7`) shown as found** (its quoted line did contain a 7); 4 such values in the first run | Rupee amounts are joined across a stray mark, never across a bare space |
| A dot read for a space after a number (`96.months`) | Tenure lost, so **49 of 60 rough photos handed over** in the first run | The clean-up turns that dot into a space |
| `No` glued to the next word (`Nopart-prepayment`) | A zero charge could not be shown as found | The clean-up separates "No" before these words |
| A rule split a misread word (`acc0unt` became `acc 0 unt`) | Garbled text | A lone 0 or 1 inside a word is read as the letter first |
| A month glued to its year by a mark (`5April:2021`) | Date missing | The month rule no longer needs a word boundary |
| A stray full stop after the lender (`Lantern Finance.`) | A wrong lender name shown as found | The demo reader drops trailing marks from a name |
| The demo reader wanted exact spaces and full stops | Many fields missing on scans | Its patterns allow a missing space, colon or full stop; text PDFs read exactly as before |
| The test pictures' page cut went through a line of text | Two-page reads lost a line (a fault in the test pictures, not the reader) | The cut is made in the white gap between lines |
| A trial engine setting (no "dilation") found one more line in a small test | It made rough photos much worse in the full run (17 hand-overs, 7 wrong values) | Undone: the default settings measured best |

Also changed because of this work: the old test "a scanned image is refused politely" now checks that a blank scanned page is read by OCR and handed over asking for a clearer scan.

## Files

| What | Where |
|---|---|
| OCR engine, clean-up, hand-overs | `src/loanpilot/agents/document_reader/ocr.py` |
| Reading any file (`letter_text`, `Letter`), scan masking (`scanned_personal_values`) | `src/loanpilot/agents/document_reader/reader.py` |
| The demo reader, tolerant of OCR text | `src/loanpilot/agents/document_reader/offline_reader.py` |
| Scanned pictures made in code (for tests and the report) | `src/loanpilot/agents/document_reader/scans.py` |
| The accuracy report | `src/loanpilot/agents/document_reader/scan_eval.py` → [accuracy-report.md](accuracy-report.md) |
| Routes: `/api/read` (a photo too), `/api/read-pages`, two new demos | `src/loanpilot/agents/document_reader/webapp.py` |
| The screen: upload a PDF or photos, "Reading…", the scan banner | `src/loanpilot/screens/confirm.html` |
| Tests (48) | `tests/agents/document_reader/test_ocr.py`; `test_reader.py` (one test updated) |
| Browser check | `scripts/check_screens.js` (a scan demo and a real two-photo upload) |
| The install extra | `pyproject.toml`: `ocr = ["rapidocr-onnxruntime>=1.2.3"]` |
| The master rule book, aligned (D-059 said scans were out of scope) | `rulebook/AGENT-RULEBOOK.md`: the out-of-scope line in Part 9, 10.1 Document Reader (job, hand-overs, a rule for a scan's text), Part 11 (stop and hand over) |

## Run and test it

```bash
pip install -e ".[dev,web,ocr]"          # ocr adds about 460 MB (onnxruntime, OpenCV, numpy)
python3 -m pytest -q tests/agents/document_reader
python -m loanpilot.agents.document_reader.scan_eval      # rebuilds accuracy-report.md (a few minutes)
uvicorn loanpilot.backend.app:app --port 8000             # then open /upload
```

On the screen: choose photos or a PDF with "Choose Files", or pick "a scanned photo of a letter" or "a rough phone photo of a letter" under **Try a hard case**.

## Honest limits

- The pictures are made in code from the letters' own text, in one typeface. Real phone photos (shadows, folds, perspective, stamps, colour backgrounds) are harder. Handwriting is not read.
- Measured with the scripted demo reader, not the live AI.
- About 1.5 seconds a page on this machine, and about 460 MB more to install.
- Names are found from labelled header lines; a name only in the body of the letter can still reach the model (as for text PDFs).
