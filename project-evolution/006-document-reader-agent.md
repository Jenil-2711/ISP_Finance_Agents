# 006. The Document Reader agent, built with the spec-driven procedure

**Date and day:** 15 December 2026, Day 5
**Pull request:** none yet (work is on the branch `claude/exciting-darwin-qvhvwd`)

## What changed

- Built agent 1, the **Document Reader**, with Matt Pocock's skills: a grilling round (19 questions), a glossary (`GLOSSARY.md`), ADR 0001 (an agent never assumes a missing value), a prototype of three screens (we chose "paper beside the details"), a spec, seven tickets, the build, an independent review and a look-back.
- Added dataset v1.1: 60 sample sanction letters (text PDFs) with checksums and tests. No v1 file changed.
- Added the reader, the borrower's confirmation flow and a web confirmation screen, with a scripted demo reader for offline use.
- Added the agent runtime (a safe loop for AI agents with a fake model client), 11 engine tools, and `MissingInformation`: the engine now stops and asks instead of using a zero fee (supersedes D-024).
- Ran the Roast Room on the question "should we build it in a way that sells": GO WITH CONDITIONS, Option B.
- Wrote the 500-word reflection note (.docx) for the submission.
- Reorganised the repository: code in `src/loanpilot/agents/document_reader/`, tests in `tests/agents/document_reader/`, and everything else about the agent in `Agents/document-reader/`. Specs and tickets now live in `Agents/<agent-slug>/` (the issue tracker setting changed from `.scratch/`). Screenshot scripts moved to `scripts/screenshots/`.

## Why

The first agent needed a plan before code, so that decisions were written down and one wrong assumption (which agent first) was caught early. Putting all of an agent's non-code material in one folder makes each agent easy to find, review and hand over, and gives the next four agents a worked example.

## How to reproduce

```bash
pip install -e ".[dev,web]"
python3 -m pytest -q
uvicorn loanpilot.agents.document_reader.webapp:app --port 8765
```

## Result

- 474 tests pass (310 before this change).
- Accuracy with the scripted demo reader: 960 of 960 fields on 60 clean letters, 307 of 307 difficult letters handled correctly. The live AI has not been measured yet.
- The independent review found 10 problems (two high); all are fixed with tests.
- Open: connect the live AI and measure it, test on real redacted letters, then build agents 2 to 5.
