"""Agent 2, the Refinance Monitor: watches for what changes a loan and says whether switching pays (Switch, Stay, Negotiate or Wait).

verdict.py          the verdict, derived by code from the engine's own results (pure code)
monitor.py          the request, the guarded tools, the recording tool that enforces the verdict, and the outcome
monitor_eval.py     the verdict on every open loan, against an independent check

Specification, tickets and reports: `Agents/refinance-monitor/` at the repository root. Role card: `Agents/refinance-monitor/role-card.md`.
"""
from .monitor import MONITOR_EVENTS, MonitorOutcome, MonitorRequest, MonitorSession, start_monitor  # noqa: F401
from .verdict import ESTIMATE_NOTE, NEGOTIATE, STAY, SWITCH, VERDICTS, WAIT, Verdict  # noqa: F401
