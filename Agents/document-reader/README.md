# Agent 1: Document Reader

The borrower gives it one sanction letter: a PDF, or photos of its pages, or a scanned PDF (read by OCR on this computer: the picture never leaves it, D-060). It hides personal data, reads out 16 loan details, and shows each with the exact sentence it came from and a status: **found**, **uncertain** or **missing**. It never calculates, never guesses and never assumes a missing value, not even zero ([ADR 0001](../../docs/adr/0001-never-assume-a-missing-value.md)). The borrower checks, edits or fills in each field and confirms. Nothing is used until they do.

## What is in this folder

| Path | What it is |
|---|---|
| [spec.md](spec.md) | The specification: problem, solution, 23 user stories, decisions, tests, out of scope |
| [tickets/](tickets/) | Eight tracer-bullet tickets (01 to 08), all done; 08 is scanned letters |
| [prototype/](prototype/) | The throwaway prototype: three versions of the confirmation screen (we chose B, "paper beside the details") |
| [screenshots/](screenshots/) | Nine screenshots of the first version, one per state |
| [reports/accuracy-report.md](reports/accuracy-report.md) | 60 clean letters (960 of 960 fields) and 307 difficult letters, measured with the scripted demo reader |
| [scanned-letters/](scanned-letters/README.md) | Version 1.1, scanned letters read by OCR (ticket 08, D-060): what was built, the [accuracy report](scanned-letters/accuracy-report.md), the bugs found and fixed, screenshots |
| [reports/review.md](reports/review.md) | The independent review: 10 findings, all fixed |
| [reports/retro.md](reports/retro.md) | The look-back on how we built it |
| [roast-room/](roast-room/README.md) | The Roast Room session: should we build it in a way that sells? Verdict: GO WITH CONDITIONS, Option B |
| [reflection/](reflection/) | The 500-word reflection note for the submission (.docx), its build script and figures |

## Where the code, tests and data are

| What | Where |
|---|---|
| Code | `src/loanpilot/agents/document_reader/` (reader, OCR for scanned letters, confirmation, offline reader, accuracy, scan accuracy, scans made in code, web screen) |
| Tests | `tests/agents/document_reader/` and `tests/test_letters.py` |
| 60 sample letters | `data/v1.1/letters/` (made by `src/loanpilot/dataset/letters.py`, with checksums) |
| Shared words and decisions | `GLOSSARY.md`, `docs/adr/`, `project-evolution/decisions.md` (D-032 to D-036) |

## Run it

```bash
pip install -e ".[dev,web,ocr]"   # ocr: read scanned letters (optional; about 460 MB)
python3 -m pytest -q
uvicorn loanpilot.agents.document_reader.webapp:app --port 8765
```

Open http://localhost:8765. With no live AI connected, the screen uses a scripted demo reader and says so in the top corner. To rebuild the sample letters: `python -m loanpilot.dataset.letters`. To rebuild the accuracy report: `python -m loanpilot.agents.document_reader.reader_eval`; for scanned letters: `python -m loanpilot.agents.document_reader.scan_eval` (a few minutes). To retake the screenshots: `node scripts/screenshots/document_reader.js`.

## Honest limits

- The accuracy figures come from a scripted stand-in for the AI, so they test the code around the model, not the live AI. They must be repeated with the live AI.
- The 60 letters are made up by our own generator. The Roast Room advisors asked for tests on real, messy letters.
- Scanned letters are measured on pictures made in code from the letters' own text in one typeface; real phone photos (shadows, folds, perspective, stamps, handwriting) are harder. Handwritten letters are out of scope.
- Names are hidden when they appear in a labelled header line (`Borrower:`, `Co-applicant:`, `Dear X,`); a name that appears only in the body of a letter can still reach the model.

## Next

Connect the live AI and measure it; test on real, redacted letters; then the other four agents.

## Submission map (15 Dec 2026)

| Task | Where |
|---|---|
| 1. The spec-driven procedure | grill: [grilling-log.md](grilling-log.md); prototype: [prototype/](prototype/) and [screenshots/](screenshots/); spec: [spec.md](spec.md); tickets: [tickets/](tickets/); build: `src/loanpilot/agents/document_reader/` with tests in `tests/agents/document_reader/`; review and look-back: [reports/](reports/) |
| 2. Roast Room analysis | [roast-room/](roast-room/README.md): [idea card](roast-room/idea-card.md), [verdict](roast-room/verdict.md) |
| 3. 500-word reflection | [reflection/](reflection/) |

## Reading letters of any layout (D-072)

**Disclaimer: ready, but not switched on in the live website.** The layout restructuring (D-072) is built and tested and is in the repository, but it is OFF by default and is not used by the hosted website. The website's backend runs on Render's free plan, which cannot run the OCR engine that scanned letters need (it needs more memory than the free plan's 512 MB), so the feature waits for a plan upgrade. To use it on a computer with the OCR extra installed, set `LOANPILOT_LAYOUT_RESTRUCTURE=1` before starting the app. The code: `src/loanpilot/agents/document_reader/restructure.py`; the tests: `tests/agents/document_reader/test_restructure.py`.
