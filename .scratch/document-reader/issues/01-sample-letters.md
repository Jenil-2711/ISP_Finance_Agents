# 01: Sample sanction letters

**What to build:** Text-based PDF sanction letters for the 58 loans that have a letter in dataset v1, generated from the data with a fixed seed, with checksums and tests, in a new dataset v1.1 that changes no v1 file. The letters read like real sanction letters and give each of the 16 fields in sentence or table form.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] 58 PDFs exist, one per loan with a letter id
- [ ] Each letter states every one of the 16 fields, in words a lender would use (lakh and crore amounts)
- [ ] Checksums are recorded and a test fails if a letter changes
- [ ] No file in dataset v1 changed; its checksums still match
- [ ] Letters contain no real personal data (made-up name, IDs only)
