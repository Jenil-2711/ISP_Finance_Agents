# 02: Read a clean letter end to end

**What to build:** Give the reader one clean sample PDF and get back a draft loan record: 16 fields, each with value, citation and status found. Personal data is hidden before the model, the engine's loan checks run on the result, and a scripted model answer makes it testable offline.

**Blocked by:** 01

**Status:** done

- [x] A clean letter returns all 16 fields as found, each with its citation
- [x] The model call never receives the name, PAN or account number (test inspects the call)
- [x] The draft passes the engine's loan checks
- [x] Runs offline with the scripted model; run is logged

## Comments

Done 15 Dec 2026. `src/loanpilot/agents/document_reader/reader.py` (reader), `src/loanpilot/agents/document_reader/offline_reader.py` (offline stand-in model), `tests/agents/document_reader/test_reader.py` (64 tests: all 60 letters match the dataset; privacy proven by inspecting the model call; a made-up citation is never trusted). The reader takes the borrower name from the letter header by code, because a name cannot be found by pattern.
