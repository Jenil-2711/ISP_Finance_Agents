# 014. The Refinance Monitor agent

**Date and day:** 18 December 2026, Day 8
**Pull request:** none yet

## What changed

- Built agent 2, the Refinance Monitor, with the full procedure in order: grilling (M1 to M8) first, then a throwaway prototype (version A chosen), spec, tickets, build, an independent review, and a look-back. Code: `src/loanpilot/agents/refinance_monitor/` (`monitor.py`, `verdict.py`, `monitor_eval.py`); tests: `tests/agents/refinance_monitor/` (51); folder: `Agents/refinance-monitor/`.
- The verdict (Switch, Stay, Negotiate, Wait) is derived by code from the engine's own checks; the AI fetches evidence and can only record that verdict, only once the evidence is in (D-045). The lender's conversion fee is asked for, never assumed; the transfer answer is shown meanwhile, marked incomplete. DC06 is Stay, naming the teaser. No AI words reach the outcome.
- Engine: `prefer_same_lender`, `saving_after_cost` and `NEGOTIATE_SHARE_PCT` (the 90% rule), tested.
- `record_verdict` added to the Monitor's role card and the run tools. The role card's wrong "129 MCLR loans" line was corrected.
- The independent review found 9 real issues and 1 extra, all fixed (see `Agents/refinance-monitor/reports/review.md`).

## Why

Plan item 4.4. The plan's check is "no verdict contradicts the engine"; deriving it in code makes that provable on every loan.

## How to reproduce

```bash
pip install -e ".[dev,web,mcp]"
python3 -m pytest -q
python -m loanpilot.agents.refinance_monitor.monitor_eval
```

## Result

All tests pass. On all 1,483 loans: 22 Switch, 1,183 Stay, 278 Wait, none differing from the independent check; the 129 MCLR loans are asked for the fee. Negotiate cannot be shown on dataset v1 (no MCLR loan's repricing passes the margin check, even with a fee of zero); its rule is tested on made-up engine results.
