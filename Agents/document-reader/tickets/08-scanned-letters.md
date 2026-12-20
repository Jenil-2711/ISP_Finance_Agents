# 08: Read scanned letters (photos and scanned PDFs)

**What to build:** The Document Reader also reads a sanction letter given as photos (JPG or PNG, up to 5 pages, in order) or as a scanned PDF. The pictures are read by OCR on this computer (RapidOCR, offline); the text then goes through the same masking, screening, citation checks and engine checks as a text PDF (D-059).

**Blocked by:** 02, 04, 06

**Status:** done

- [x] A photo, a scanned PDF and several photos of one letter are read as one letter; a text PDF is still read from its text
- [x] OCR slips are cleaned by fixed rules that never add content (digits in amounts, glued words, stray marks); codes such as a PAN, an IFSC or an email are never changed
- [x] A value is "found" only when a quoted line of the text supports it (the same rule as a PDF); the screen says the letter was read from a scan and asks the person to check every value
- [x] Nothing personal from a picture reaches the AI: on a scan, whatever follows a personal label (PAN, Aadhaar, account, mobile, phone, email, address) is hidden too, so a PAN the OCR misread is still masked
- [x] A blank, unreadable or too-unclear picture, more than 5 pages, a PDF mixed with photos, or a missing OCR engine hands over with a plain reason, never a guess
- [x] Accuracy report over all 60 letters as clean scans and rough phone photos, plus scanned PDFs and two-page photos

## Comments

Done 20 Dec 2026. Code: `src/loanpilot/agents/document_reader/ocr.py` (the engine and the clean-up), `reader.py` (`letter_text`, `Letter`, `scanned_personal_values`), `scans.py` (scanned pictures made in code for the tests and the report), `scan_eval.py` (the report), `webapp.py` (`/api/read` takes a photo, `/api/read-pages` takes several, two new demos), `screens/confirm.html` (upload of a PDF or photos, the "read from a scan" banner). Tests: `tests/agents/document_reader/test_ocr.py`. Everything about this work (what was built, the accuracy report, the bugs found and fixed, screenshots): [scanned-letters/](../scanned-letters/README.md).
