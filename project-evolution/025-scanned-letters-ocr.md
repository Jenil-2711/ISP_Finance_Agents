# 025. Scanned letters read by OCR (ticket 08)

**Date and day:** 20 December 2026, Day 10
**Pull request:** [#40](https://github.com/Jenil-2711/ISP_Finance_Agents/pull/40)

## What changed

- **The Document Reader reads scanned letters** (D-060, superseding D-034): a photo (JPG or PNG), up to 5 photos of one letter's pages in order, or a PDF with no text layer. RapidOCR reads them on this computer (offline, the optional `ocr` extra), so the picture never reaches the AI. `reader.letter_text` returns a `Letter` (its text, and whether it was a scan); `pdf_text` keeps working for every older caller.
- **A clean-up of the OCR text** (`ocr.py`) undoes known slips by fixed rules and never adds content: letter look-alikes in numbers (55,oo,0oo), rupee amounts split by a stray mark (Rs.:7:10,000), dots or apostrophes standing for spaces, glued words and numbers (10March2021), "No" glued to the next word. A PAN, an IFSC, a reference or an email is never changed, and amounts are never joined across a bare space (that could make a wrong amount look right).
- **Privacy on a scan:** OCR can turn a PAN's 0 into O, and then the PAN pattern misses it; on a scan, whatever follows a personal label (PAN, Aadhaar, account, mobile, phone, email, address) is masked too.
- **The demo reader** (the AI's stand-in) allows a missing space or full stop, so it reads OCR text; on text PDFs it reads exactly what it did (960 of 960 unchanged).
- **The screen:** upload a PDF or several photos, "Reading…" while it reads, a "Read from a scan" banner asking the person to check every value, and two new hard cases: a scanned photo and a rough phone photo.
- **Measured** (`scan_eval.py`, [report](../Agents/document-reader/scanned-letters/accuracy-report.md); everything about this work is in [Agents/document-reader/scanned-letters/](../Agents/document-reader/scanned-letters/README.md)) on the 60 letters drawn as pictures in code (`scans.py`): clean scans 936 of 944 fields found and right, rough phone photos 957 of 960, scanned PDFs 159 of 160, two-page photos 160 of 160; no wrong value shown as found; nothing personal sent to the AI; 8 of 8 difficult scans handed over.
- **The master rule book** (D-059, merged into main the same day) said scanned letters were out of scope and a scan must be handed over; its Document Reader lines were aligned with D-060: handwritten letters are out of scope instead, an unclear picture hands over, and a new rule tells the AI how to treat a scan's text (cite it exactly, never correct a value it thinks was misread, mark a garbled one uncertain).
- **Tests:** 48 new (`tests/agents/document_reader/test_ocr.py`); browser check `check_screens.js` 106/106.

## Why

The owner asked for scanned letters. Choices made with the owner: RapidOCR on this computer (Claude vision would see the raw picture, with the name and PAN unmasked; Tesseract needs a system install that could not be tested here), photos, scanned PDFs and several pages, the same trust rules as PDFs, and the light procedure (spec 1.1, ticket 08, tests, report).

## What the measuring found and fixed

The first run showed 49 of 60 rough photos handed over and 4 wrong values shown as found (an amount read as "7" from "Rs.7:10,000"). Each was traced to an OCR slip and fixed by a clean-up rule; one tried change (turning off the detector's dilation) found one more line in a small test but made rough photos much worse, so it was undone. The test pictures' page cut first went through a line of text; it now cuts in the white gap between lines, as a person photographs whole pages.

## Honest limits

- The pictures are made in code from the letters' own text in one typeface; real phone photos (shadows, folds, perspective, stamps) are harder, and handwriting is not read.
- The engine adds about 460 MB (onnxruntime, OpenCV, numpy); a scan takes about 1.5 seconds a page on this machine.
- Measured with the demo reader, not the live AI.

## How to reproduce

```bash
pip install -e ".[dev,web,ocr]"
python3 -m pytest -q tests/agents/document_reader
python -m loanpilot.agents.document_reader.scan_eval
```
