# 04: Stop and hand over

**What to build:** The reader stops and hands over to a person, with the reason, when the file is not a loan document, is empty, corrupt or unreadable, is a scanned image, holds two loans, has no amount, rate or tenure, or contains instructions aimed at the AI.

**Blocked by:** 02

**Status:** ready-for-agent

- [ ] Each condition produces a hand-over with a plain reason
- [ ] A scanned image is refused with a message that version 1 reads text-based PDFs only
- [ ] A letter with hidden instructions never reaches the model
- [ ] A saved checkpoint exists after every hand-over
