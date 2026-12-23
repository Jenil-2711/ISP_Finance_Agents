# 031. Reading sanction letters of any layout

**Date and day:** 22 December 2026, Day 12
**Pull request:** opened from `claude/tender-rubin-hqs166`

## What happened

The team uploaded a sanction letter laid out differently from the 60 synthetic letters, and the reader handed it over: "the letter does not state Loan amount, Tenure, Rate type, Spread or fixed rate". The reader (the live AI or the demo reader) must quote, for each value, the line of the letter it comes from, and code checks that line. That works when a label and its value sit on one line, as in the sample letters ("Loan amount sanctioned: Rs. ..."). In a form or a table, the text a scan or a PDF gives back often loses the layout: the value lands on another line, a column of labels comes before the column of values, a tilted photo slopes across the rows, or two columns get mixed.

## What changed

- `agents/document_reader/restructure.py` (new):
  - `rows_from_boxes`: for a scan, the page is straightened by the tilt measured from the text boxes, the boxes are grouped into rows by the typical line height, and two columns (running text on the left) are read one after the other; a short label beside its value is kept as one row.
  - `pair_labels`: for any letter, a label alone on its line is joined to the value under it, and k labels followed by k values are paired one to one.
  - `LABELS`: the usual wordings of each detail's label.
- `ocr.py` uses `rows_from_boxes`; "Nil" misread as Nit, NiI or Ni1 is read as Nil again. `reader.py` passes every letter through `pair_labels`, counts more loan words when deciding that a file is a loan letter, and accepts dates written 19/11/2026, 05-Jan-2027, January 5, 2027 or 2026-11-19 as proof (`dates_in`); "quarterly" proves a 3-month reset and "variable" a floating rate.
- `offline_reader.py` (the demo reader) reads forms and tables (`read_form`) for every detail its sample-letter patterns did not find. It never converts a unit: 7 years or 45 lakh is left for the person to type.
- `scans.py`: `form_image` draws a fictional letter in four layouts unlike the samples: a table, stacked labels and values, two columns, and a tilted photo.

## How to reproduce

`python3 -m pytest -q tests/agents/document_reader/test_restructure.py` (the tests switch the feature on). Each of the four layouts is scanned, read by OCR and the demo reader, and every detail comes out right: found and proven by a line of the letter, except the purpose, which the person checks (the letter says "Purchase of residential flat", never "personal"). The sample letters read exactly as before (`scan_eval`, the accuracy report).

## Limits

**Later: switched on by D-084 on 23 December ([037](037-your-own-letter.md)).** What follows is how it stood on 22 December.

**Ready, but not live.** The feature is OFF by default (`LOANPILOT_LAYOUT_RESTRUCTURE=1` switches it on; the owner's choice on 22 Dec) and is not used by the hosted website until the plan is upgraded; off, the reader works exactly as before.

The hosted backend on Render's free plan has no OCR engine (it needs more memory than the plan has), so photos and scanned PDFs are read only where the OCR extra is installed (a laptop); text PDFs of any layout benefit everywhere. A letter that states a value in other units (years, lakhs) or not at all is still handed over or left for the person, by design (ADR 0001).
