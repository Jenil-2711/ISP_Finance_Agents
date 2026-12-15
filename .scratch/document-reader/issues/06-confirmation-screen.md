# 06: Confirmation screen (version B)

**What to build:** The web page from the chosen prototype: the letter on the left with proof sentences highlighted, the details on the right with status colours, a Confirm button that stays off until settled, and Cancel.

**Blocked by:** 05

**Status:** done

- [x] Upload a PDF, see the letter and the 16 fields
- [x] Proof sentences are highlighted in the letter
- [x] Missing and uncertain fields are highlighted and block Confirm
- [x] Works with the scripted model offline
- [x] A screenshot of each state is saved

## Comments

Done 15 Dec 2026. `src/loanpilot/webapp.py` + `src/loanpilot/web/confirm.html` (run: `uvicorn loanpilot.webapp:app`). Screenshots of every state in `docs/images/document-reader/`. 8 tests in `tests/test_webapp.py`. The screen says "demo reader" whenever the scripted reader is in use.
