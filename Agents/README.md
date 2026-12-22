# Agents

LoanPilot has five agents. Each one has a folder here for everything about it that is not code, and a package for its code.

| # | Agent | Job | Status | Folder |
|---|---|---|---|---|
| 1 | **Document Reader** | Reads a sanction letter (a PDF, photos of its pages or a scanned PDF, scans by OCR on this computer) and shows the loan details, with proof, for the borrower to confirm | Built (demo reader; live AI not yet connected) | [document-reader/](document-reader/README.md) |
| 2 | Refinance Monitor | Watches for rate changes, income changes, bonuses and better offers, and says Switch, Stay, Negotiate or Wait | Built (scripted AI stand-in; live AI not yet connected) | [refinance-monitor/](refinance-monitor/README.md) |
| 3 | Scenario | Sets up the "what if" options (and any change the person asks to try) and has the calculation engine price them | Built (scripted AI stand-in; live AI not yet connected) | [scenario/](scenario/README.md) |
| 4 | Planner | Picks the best option and proposes it | Built (scripted AI stand-in; live AI not yet connected; refinance cases wait for agent 2) | [planner/](planner/README.md) |
| 5 | Explainer | Explains the proposal in plain words; code fills every figure from the engine through slots | Built (scripted AI stand-in; live AI not yet connected) | [explainer/](explainer/README.md) |

**LoanPilot Help** (the signed-in help chat) is not an agent but has a folder here too: [loanpilot-help/](loanpilot-help/README.md).

The tools the agents use are also offered through MCP: see [docs/mcp](../docs/mcp/README.md).

The calculation engine (`src/loanpilot/engine/`) does every calculation. No agent does any maths. A person decides.

## Where things live

| What | Where |
|---|---|
| Spec, tickets, prototype, screenshots, reports, Roast Room, reflection | `Agents/<agent-slug>/` |
| Code | `src/loanpilot/agents/<agent_name>/` |
| Tests | `tests/agents/<agent_name>/` |
| Sample data (for example the 60 sample letters) | `data/` |
| Scripts, such as screenshot tools | `scripts/` |
| Shared words and decisions | `GLOSSARY.md` and `docs/adr/` at the repository root |

## The same folder for every agent

Every agent folder in `Agents/<agent-slug>/` has the same parts, taken from the Document Reader. The code and tests mirror it too.

| Part | Document Reader | Scenario | Planner | Refinance Monitor | Explainer |
|---|---|---|---|---|---|
| `README.md` (what is here, where the code is, run it, honest limits, next) | yes | yes | yes | yes | yes |
| `role-card.md` | yes | yes | yes | yes | yes |
| `grilling-log.md` | yes | yes | yes | yes | yes |
| `spec.md` | yes | yes | yes | yes | yes |
| `tickets/` | 8 | 7 | 7 | 7 | 7 |
| `prototype/` (throwaway, three versions, the chosen one named in the spec) | yes | yes | yes | yes | yes |
| `screenshots/` (the real screen's states) | yes | placeholder until L6 | placeholder until L6 | placeholder until L6 | placeholder until L6 |
| `reports/accuracy-report.md`, `review.md`, `retro.md` | yes | yes | yes | yes | yes |
| `roast-room/`, `reflection/` | yes | no | no | no | no |
| A later version's own folder (what it adds, its report, bugs fixed, screenshots) | `scanned-letters/` (1.1, OCR) | no | no | no | no |

`roast-room/` and `reflection/` were the submission tasks for the first agent only; they are not part of the standard folder (decided 18 Dec 2026). A later version of an agent gets its own subfolder, named for what it adds, as `document-reader/scanned-letters/` (20 Dec 2026, D-060).

| Code and tests | Where |
|---|---|
| The agent: main module named for the job, a second module where there is real logic, an accuracy sweep | `src/loanpilot/agents/<agent_name>/` (`reader.py` + `confirmation.py` + `reader_eval.py`, and for scans `ocr.py` + `scans.py` + `scan_eval.py`; `scenario.py` + `scenario_eval.py`; `planner.py` + `ranking.py` + `planner_eval.py`; `monitor.py` + `verdict.py` + `monitor_eval.py`; `explainer.py` + `slots.py` + `explainer_eval.py`) |
| Unit tests, and the accuracy test in its own file | `tests/agents/<agent_name>/` (`test_reader.py`, `test_reader_accuracy.py` and `test_ocr.py`; `test_scenario.py` and `test_scenario_accuracy.py`; `test_planner.py`, `test_ranking.py` and `test_planner_accuracy.py`; `test_monitor.py`, `test_verdict.py` and `test_monitor_accuracy.py`; `test_explainer.py` and `test_explainer_accuracy.py`) |
| Pieces shared by the agents that call the engine's tools (guards, event tap) | `src/loanpilot/agents/common.py` |

## Adding the next agent

Follow the same seven steps (grill, prototype, spec, tickets, build, review, look back), in that order: the Scenario agent and the Planner were built first and grilled afterwards, which cost rework. Create `Agents/<agent-slug>/` with every part in the table above, and put the code and tests in the matching `agents/` sub-folders. The Document Reader folder is the worked example.
