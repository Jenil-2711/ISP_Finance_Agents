# Setup

How to install, run and check LoanPilot. Everything here is taken from `README.md`, `pyproject.toml` and the scripts in the repository.

## Requirements

- Python 3.11 or later.
- Git.
- Optional: Node.js with the `playwright` npm package (only to retake screenshots or run the XSS check), and the `docx` npm package (only to rebuild the reflection note).
- No API key is needed to run or test anything. A free Gemini key (Google AI Studio) is needed only to run the agents on the live AI (D-061); see [the testing guide](../../Project-architechture/gemini-live-ai/TESTING-GUIDE.md).
- The OCR engine for scanned letters (the `ocr` extra) needs Python 3.13 or older.

## Install

```bash
git clone https://github.com/Jenil-2711/ISP_Finance_Agents.git
cd ISP_Finance_Agents
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev,web,mcp,ocr]"
```

The extras in `pyproject.toml`:

| Extra | Adds | Needed for |
|---|---|---|
| (base) | `anthropic>=0.40` | The live model client |
| `dev` | `pytest>=8` | Running tests |
| `web` | `fastapi>=0.110`, `uvicorn>=0.29`, `pypdf>=4`, `reportlab>=4`, `httpx>=0.27`, `feedparser>=6` | The web app and the Document Reader screen, reading PDFs, generating the sample letters, the news search engine (D-062) |
| `mcp` | `fastmcp>=3` | The MCP server and its tests (`tests/mcp_server/`) |

Install all three extras. Without `mcp`, the MCP test file fails to import.

## Check it works

```bash
python3 -m pytest -q
```

All tests should pass (703 were collected on 16 December 2026). Run this before saying anything is done (project rule in `CLAUDE.md`).

## Run the Document Reader screen

```bash
uvicorn loanpilot.agents.document_reader.webapp:app --port 8765
```

Open http://localhost:8765. With no `ANTHROPIC_API_KEY` set, the screen uses the scripted demo reader and says "demo reader" in the top corner. Pick a sample letter (`SL0001` to `SL0060`), upload your own PDF or photos of a letter (JPG or PNG, up to 5 pages; read by OCR on this computer, which needs the `ocr` extra), or try the built-in hard cases: missing field, unclear field, two loans, hidden instruction, not a loan, a scanned photo and a rough phone photo.

## Run the MCP server

```bash
python3 -m loanpilot.mcp_server
```

Add it to Claude Code (use the full path of your Python if you use a virtual environment):

```bash
claude mcp add loanpilot -- python3 -m loanpilot.mcp_server
```

```bash
claude mcp list
```

```bash
claude mcp remove loanpilot
```

Try it without Claude:

```bash
python3 -m loanpilot.mcp_server.demo_client
```

It starts the server, lists the 26 tools, calls three, and shows one call refused because the person has not given the lender's fee. Safety layers and the server card: [docs/mcp](../mcp/README.md).

## Rebuild generated material

| What | Command | Notes |
|---|---|---|
| Dataset v1 | `python -m loanpilot.dataset.generate` | Comes out identical every time; a test checks it byte for byte |
| Sample sanction letters (v1.1) | `python -m loanpilot.dataset.letters` | Writes `data/v1.1/letters/` and `SHA256SUMS`; letters are identical on every run |
| Document Reader accuracy report | `python -m loanpilot.agents.document_reader.reader_eval` | Regenerates the accuracy report in `Agents/document-reader/reports/` |
| Demo case results | `python scripts/demo_cases_report.py` | Writes `docs/demo-cases-results.md` from tool results |
| Skill test report | `python scripts/test_each_skill.py` | Runs each skill's tests in a separate process; writes `docs/skill-test-report.md` |
| Repository map | `python scripts/repo_map.py` | Rewrites `Project-architechture/intermediate-repo-structure.md`; `tests/test_repo_map.py` fails if it is out of date |

Never edit `data/v1/` or `data/v1.1/` by hand; the project permissions block it and a test compares them with their checksums.

## Checks you can run

| Check | Command | Expected |
|---|---|---|
| Secret scan | `python scripts/secret_scan.py` | No secrets in any tracked or new file |
| Tool sweep | `python scripts/sweep_tools.py` | Calls the read-only tools on all 1,483 loans and 1,000 borrowers; gate refusals and crashes must be 0 (last recorded run: 14,959 calls) |
| XSS check | `node scripts/screenshots/xss_check.js` (app running on port 8766) | A lender name with HTML is shown as text; 0 injected elements |
| Screenshots | `node scripts/screenshots/document_reader.js` (app running on port 8765) | Retakes the nine screenshots in `Agents/document-reader/screenshots/` |

## Configuration

`.env.example` lists the setting names (never values). The app does **not** read a `.env` file by itself: set the values in the terminal that starts the app (`export NAME=value` on Mac or Linux, `$env:NAME = "value"` in PowerShell). Never commit a key.

| Name | Meaning |
|---|---|
| `LOANPILOT_PROVIDER` | Which AI runs the agents: `demo` (the default), `gemini` or `anthropic` (D-061). Without a key for the chosen one, the app runs on the demo model and says so |
| `GEMINI_API_KEY` | The free Gemini key from Google AI Studio |
| `LOANPILOT_GEMINI_MODEL`, `LOANPILOT_GEMINI_RPM`, `LOANPILOT_GEMINI_REQUESTS_PER_DAY`, `LOANPILOT_GEMINI_API_VERSION` | The Gemini model (default `gemini-3.5-flash-lite`) and the limits the app keeps to (10 a minute, 500 a day; check AI Studio), and the API version (`v1beta`) |
| `ANTHROPIC_API_KEY` | Claude, kept for later (needs a paid key). With no `LOANPILOT_PROVIDER`, a Claude key alone still selects Claude |
| `LOANPILOT_PRICE_INPUT_PER_MTOK`, `LOANPILOT_PRICE_OUTPUT_PER_MTOK` | Prices in rupees per million tokens, used for the cost cap. Left empty: Claude Sonnet 5.5's list price at 90 rupees per dollar, ₹180 and ₹900 (D-055). Set them only to override that |
| `LOANPILOT_COST_CAP_PER_RUN`, `LOANPILOT_COST_CAP_PER_DAY` | The most one run and one day may cost, in rupees. Left empty: ₹50 a run and ₹500 a day (D-055) |
| `LOANPILOT_NEWS_INTERVAL_MIN`, `LOANPILOT_NEWS_FAIL_LIMIT` | The news search engine (D-062), which runs only with a live AI: minutes between checks (default 15), and how many checks in a row a source may fail before the footer says "news check partly paused" (default 4) |

The key is never stored in the repository or written to a log. `python scripts/secret_scan.py` checks this.

## Project permissions

`.claude/settings.json` denies the file tools from editing `data/v1/` and `data/v1.1/` or reading `.env` files, and blocks `git push --force`, `git reset --hard` and `rm -rf`. It allows `python3 -m pytest`, the secret scan and the per-skill test run. It is a guard rail, not a sandbox.

## Folder map

```
src/loanpilot/        package: engine/, agents/, workflow/, mcp_server/, dataset/, and the shared modules
tests/                tests, mirroring src/ (tests/agents/<agent>/, tests/workflow/, tests/mcp_server/)
data/                 v1 (frozen) and v1.1 (60 sample letters)
Agents/               per agent: spec, tickets, prototype, screenshots, reports, role card
skills/               the 49 skills
docs/                 documentation
scripts/              helper scripts
```

Agent code goes in `src/loanpilot/agents/<agent>/`, its tests in `tests/agents/<agent>/`, and everything else about it in `Agents/<agent-slug>/` (see [Agents/README.md](../../Agents/README.md)).

## Working with the spec-driven skills

The build procedure (grill, prototype, spec, tickets, implement, review, look back) uses Matt Pocock's skills, installed once per user from https://github.com/mattpocock/skills and not copied into this repository. Their per-repository settings: [docs/agents/](../agents/README.md) (issue tracker in `Agents/<agent-slug>/`, triage labels, domain docs).
