"""Agent 4, the Planner: picks the best of the options the Scenario agent priced, says why, and proposes it. The person decides.

ranking.py  decisions, the engine's own ranking, "close" options (pure code)
planner.py   the request, the guarded tools, the recording tool that enforces the ranking, and the outcome

Specification, tickets and reports: `Agents/planner/` at the repository root. Role card: `Agents/planner/role-card.md`.
"""
from .planner import PlannerOutcome, PlannerRequest, PlannerSession, Recommendation, start_planner  # noqa: F401
from .ranking import DEFAULT_GOAL, GOALS, Candidate, Decision  # noqa: F401
