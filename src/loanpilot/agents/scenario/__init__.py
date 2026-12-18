"""Agent 3, the Scenario agent: when something changes, set up the "what if" options and have the engine price each one.

scenario.py the request, the guarded tools, the run, and the priced options built by code from the engine's tool results

Specification, tickets and reports: `Agents/scenario/` at the repository root. Role card: `Agents/scenario/role-card.md`.
"""
from .scenario import (  # noqa: F401
    SCENARIO_EVENTS, PricedOption, ScenarioOutcome, ScenarioRequest, WhatIf, run_or_hand_over, run_scenario_agent, scenario_registry, scenario_runtime,
)
