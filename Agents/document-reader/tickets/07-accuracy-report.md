# 07: Accuracy and difficult-letter report

**What to build:** A test and report over all 60 sample letters plus the difficult set: every field compared with the dataset, every difficult letter ends in ask-the-person or hand-over.

**Blocked by:** 03, 04

**Status:** done

- [x] All 60 clean letters match the dataset on every money and rate field
- [x] Every difficult letter ends in ask-the-person or a hand-over, never a guessed value
- [x] A short report lists the results

## Comments

Done 15 Dec 2026. `src/loanpilot/agents/document_reader/reader_eval.py`, report in `Agents/document-reader/reports/accuracy-report.md`: 960 of 960 fields, 600 of 600 money/rate/date/month fields, 307 of 307 difficult letters. Measured with the scripted demo reader, so it tests the code around the model; the live AI still has to be measured.
