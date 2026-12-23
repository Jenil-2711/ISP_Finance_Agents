# Security, prompt-injection and privacy review

**23 December 2026**, before the release candidate. Covered: the backend and its public version (`3d-website/host_api.py`), uploads, the agents' runtime, LoanPilot Help, the news search engine's inputs, both websites, secrets and dependencies. Each finding was reproduced first, then fixed with a test in `tests/test_edge_cases.py`.

## Fixed

| # | Severity | Finding | Fix |
|---|---|---|---|
| 1 | High (privacy) | A phone number or PAN sent in any event field other than the question was saved unmasked and could be read back from the case. The screens never send such a field; the API accepted it | Every key and value given from outside is masked before it is saved |
| 2 | High (wrong value) | A letter saying "Rs 55 lakh" was read as **55 rupees** and marked "found", because the quoted proof stopped before the unit | A quote that stops inside a number or before its unit proves nothing: the value is "uncertain" and the person must check it |
| 3 | Medium | A question giving the AI orders reached the agents. Code still decided every outcome, so no result could change | Refused before a case opens |
| 4 | Medium | An upload of any size was held in memory (the hosted server has 512 MB), and letters being checked were kept for ever | At most 15 MB of a file is kept; the 200 latest letters are kept |
| 5 | Low | A very long question, or a booby-trapped picture, could end in a server error | Refused politely, or handed over |
| 6 | Low | An amount such as 1e400 was accepted | More than ₹1 lakh crore (10^12) is asked for again |

What came after, from the course deck on agent security: [docs/security/](../security/README.md).

The news engine's findings are in [news-search-engine-review.md](news-search-engine-review.md).

## Checked and found sound

- **Only a person decides.** No tool or agent can approve, move money or switch a loan; a decision is final.
- **Sign-in on the hosted site.** Every POST needs a login that Supabase confirms; if Supabase does not answer, nothing passes. A browser cannot name its own account.
- **Hidden instructions** in letters, tool results and news are stopped before the AI. Help refuses orders and off-topic questions in code.
- **Hostile text on screen.** HTML and scripts planted in events, reasons and letters stay text on every page of both sites, in Chromium and Firefox.
- **Files.** Only listed files are served; no path reaches another one.
- **Secrets.** `scripts/secret_scan.py` is clean, and the failure drills confirm the AI key reaches no file and no page.
- **Dependencies** (`pip-audit`). One notice: Pillow 13.0.0, CVE-2026-137940, in `ImageMath`, which this project never uses. No fixed version exists yet.

## Known limits, not fixed

| Limit | Why |
|---|---|
| A name typed in free text cannot be recognised, so it can reach the AI and the database | The masker finds patterns and names it is given. The screens ask people not to write names |
| Cases, traces and the values people give (a fee, an expected return) are shared: anyone can read them | A demo of made-up borrowers, by design (D-067, D-070). Real borrowers would need access per person. Since D-077 only the person who started a case can decide it |
| Any signed-in person can replay the news or start many cases, which uses the AI's 500 requests a day | A limit per person exists only for Help |
| No Content-Security-Policy header | The pages escape everything; adding one needs testing with the 3D scene and Supabase |
