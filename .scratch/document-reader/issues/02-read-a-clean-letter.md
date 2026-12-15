# 02: Read a clean letter end to end

**What to build:** Give the reader one clean sample PDF and get back a draft loan record: 16 fields, each with value, citation and status found. Personal data is hidden before the model, the engine's loan checks run on the result, and a scripted model answer makes it testable offline.

**Blocked by:** 01

**Status:** ready-for-agent

- [ ] A clean letter returns all 16 fields as found, each with its citation
- [ ] The model call never receives the name, PAN or account number (test inspects the call)
- [ ] The draft passes the engine's loan checks
- [ ] Runs offline with the scripted model; run is logged
