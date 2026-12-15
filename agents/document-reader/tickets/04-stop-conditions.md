# 04: Stop and hand over

**What to build:** The reader stops and hands over to a person, with the reason, when the file is not a loan document, is empty, corrupt or unreadable, is a scanned image, holds two loans, has no amount, rate or tenure, or contains instructions aimed at the AI.

**Blocked by:** 02

**Status:** done

- [x] Each condition produces a hand-over with a plain reason
- [x] A scanned image is refused with a message that version 1 reads text-based PDFs only
- [x] A letter with hidden instructions never reaches the model
- [x] A saved checkpoint exists after every hand-over

## Comments

Done 15 Dec 2026. `read_or_hand_over` in `src/loanpilot/agents/document_reader/reader.py`; stop conditions: not a loan document, empty/corrupt/scanned PDF, two loans, hidden instructions, missing amount/rate/tenure. Each saves a masked checkpoint. 10 new tests in `tests/agents/document_reader/test_reader.py`.
