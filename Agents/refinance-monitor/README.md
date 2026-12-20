# Agent 2: Refinance Monitor

It finds out what changed (a rate move, an income change, a bonus, a better offer, or, through its news search engine, a rate move in real news) and, for a refinance question about one loan, gives the **verdict**: Switch, Stay, Negotiate or Wait, with the engine's reason. Code derives the verdict from the engine's own checks; the AI fetches the evidence and can only record the engine's verdict ([D-045](../../project-evolution/decisions.md)). It never calculates, never applies for or moves a loan, and never assumes the fee your own lender charges: it asks ([ADR 0001](../../docs/adr/0001-never-assume-a-missing-value.md)). Every Switch is shown as an estimate to confirm with the bank.

## What is in this folder

| Path | What it is |
|---|---|
| [role-card.md](role-card.md) | What it may and never does, its tools, how it is tested |
| [grilling-log.md](grilling-log.md) | The design questions, each with a suggested answer, asked before any code (M1 to M8), and what the data showed |
| [spec.md](spec.md) | The specification: problem, solution, 14 user stories, decisions, tests, out of scope |
| [tickets/](tickets/) | Eight tickets: 01 to 07 (the agent), all done; 08 the news search engine, built offline |
| [news-search-engine/](news-search-engine/README.md) | The news search engine, the Monitor's "brain": real news checked every 15 minutes, numbers checked in code, applied by the engine (D-062); the owner's plan, the choices made, the open decisions |
| [prototype/](prototype/) | The throwaway prototype: three versions of the refinance view (we chose A, "verdict first") |
| [screenshots/](screenshots/) | Placeholder: the real screen (screen 6) is built in L6 |
| [reports/accuracy-report.md](reports/accuracy-report.md) | All 1,483 loans: every verdict equals an independent check (scripted stand-in for the AI) |
| [reports/batch-run.md](reports/batch-run.md) | Plan item 7.9: every borrower's open loans through the whole app on the demo model: no crash, no unexplained alert, runtime recorded |
| [reports/review.md](reports/review.md) | The independent review and what was fixed |
| [reports/retro.md](reports/retro.md) | The look-back on how we built it |

## Where the code, tests and data are

| What | Where |
|---|---|
| News search engine | `src/loanpilot/news/` (sources, reading, code checks, store, the check), `src/loanpilot/engine/market_move.py`, `src/loanpilot/backend/news_routes.py`; tests in `tests/news/` |
| Code | `src/loanpilot/agents/refinance_monitor/` (`monitor.py` the agent, `verdict.py` the verdict, `monitor_eval.py` accuracy, `batch_run.py` the batch over every borrower); the 90% rule in `src/loanpilot/engine/refinance.py`; shared pieces in `src/loanpilot/agents/common.py` |
| Tests | `tests/agents/refinance_monitor/` (`test_monitor.py`, `test_verdict.py`, `test_monitor_accuracy.py`, `test_batch_run.py`) |
| Data | none of its own: it reads dataset v1 through the engine's tools |
| Shared words and decisions | `GLOSSARY.md`, `docs/adr/`, `project-evolution/decisions.md` (D-038, D-039, D-044, D-045) |

## Run it

```bash
pip install -e ".[dev,web,mcp]"
python3 -m pytest -q tests/agents/refinance_monitor
python -m loanpilot.agents.refinance_monitor.monitor_eval
```

The second command rebuilds the accuracy report (about 40 seconds). With no live AI connected, the tests use a scripted stand-in. There is no screen for this agent yet: screen 6 is built in L6.

## Honest limits

- Tested with a scripted stand-in for the AI. Whether the live AI gathers the right evidence on its own is plan item 4.6.
- **Negotiate cannot be shown on dataset v1**: for all 129 open MCLR loans, asking the current lender to reprice never passes the margin check, even with a fee of zero. The rule is tested on made-up engine results. Only 22 of 1,483 open loans have a transfer that passes, and 278 are in a lock-in.
- The 90% Negotiate threshold is a proposed value (grilling M3), like the engine's other proposed thresholds, and can be changed in one place.
- The news search engine has not been run against the live sites yet, and the SBI-after-RBI double count is an open decision ([news-search-engine/](news-search-engine/README.md)).
- Wired into the orchestrator (`workflow/orchestrator.py`) and the backend (19 Dec, on scripted stand-ins); no screen of its own yet (L6).

## Next

Connect the live AI and measure it; build the real screen (L6); then the orchestrator, which decides when to run it and hands its result to the Planner.
