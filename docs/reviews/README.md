# Independent reviews

After each large build, a separate reviewer (a fresh agent that had not written the code) tried to break it. Findings were fixed, each with a test, before the work was merged. The Document Reader's own review is in [Agents/document-reader/reports/review.md](../../Agents/document-reader/reports/review.md).

| Date | What was reviewed | Findings | Outcome |
|---|---|---|---|
| 12 Dec 2026 | Skills, engine, rules, guards | 40 findings (two reviews) | All fixed (entry 005) |
| 15 Dec 2026 | Document Reader | NaN amount accepted; page XSS; a citation that did not support its value; fee validation; names not masked; stale ask text | All fixed, tests added (entry 006) |
| 16 Dec 2026 | Foundations: cases, routing, chart data, benchmarks | A forged saved case could skip approval; "change" on an unverified proposal; chart gaps for prepayments, moratorium and the tenure cap; unbounded benchmark output; scanner too narrow; wrong endpoint names in the architecture; a zero fee could bypass the ask for a missing value (now a person-only fact, ADR 0001) | All fixed (entry 007) |
| 16 Dec 2026 | MCP server and tool safety | Output-gate key gaps; NaN and infinity at the schema; the MCP path did not screen results; role cards not wired to tool access; claims in the docs that went further than the code | All fixed (entry 008); 596 to 702 tests |
| 23 Dec 2026 | News search engine (independent) | One bad article stopping every check; moves applied twice; news lost while the AI is away; levels of different banks subtracted; forecasts read as facts | 10 findings, all fixed: [news-search-engine-review.md](news-search-engine-review.md) |
| 23 Dec 2026 | Security, prompt injection and privacy | Personal data unmasked in some event fields; "55 lakh" read as 55 rupees; unlimited uploads | 6 findings, all fixed; limits stated: [security-review.md](security-review.md) |

## Extra checks that are in the repository

- `python scripts/sweep_tools.py`: calls the tools on all 1,483 loans and 1,000 borrowers. Last run: 14,959 calls, 0 false refusals by the output gates.
- `node scripts/screenshots/xss_check.js`: a lender name with HTML is shown as text and never runs. Last run: 0 injected elements.
- `python scripts/demo_cases_report.py`: the eight demo cases through the tools, results in [demo-cases-results.md](../demo-cases-results.md).
- `python scripts/secret_scan.py`: no secrets in the repository.
