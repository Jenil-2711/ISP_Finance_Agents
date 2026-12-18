"""Scenario agent, "done when": every option in the agent's table equals the engine's figures (role card; plan item 4.2).

The full sweep over every open loan is `python -m loanpilot.agents.scenario.scenario_eval` (about 70 seconds); this runs the eight demo
cases and a spread of loans, with a scripted stand-in for the AI.
"""

from decimal import Decimal

from loanpilot.service import LoanPilotService


def test_the_eight_demo_cases_and_a_spread_of_loans_equal_the_engines_figures():
    from loanpilot.agents.scenario.scenario_eval import DEMO, run
    svc = LoanPilotService()
    sample = list(DEMO.values()) + [l for i, l in enumerate(svc.loans) if i % 25 == 0 and int(Decimal(svc.loans[l]["outstanding_principal_inr"])) > 0]
    r = run(sample)
    assert r["problems"] == [] and r["expected"] == r["built"] and r["expected"] > 0
