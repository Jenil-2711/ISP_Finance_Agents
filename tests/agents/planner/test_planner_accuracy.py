"""Planner, "done when": only the engine's first choice can ever be recommended (role card; plan item 4.3).

The full sweep over every open loan is `python -m loanpilot.agents.planner.planner_eval` (about 25 seconds); this runs the demo loans and a
spread of loans, with a scripted stand-in for the AI.
"""

from decimal import Decimal

from loanpilot.service import LoanPilotService


def test_on_the_demo_loans_and_a_spread_of_loans_only_the_engines_first_choice_is_ever_accepted():
    from loanpilot.agents.planner.planner_eval import DEMO, run
    svc = LoanPilotService()
    sample = [l for l, _ in DEMO.values()] + [l for i, l in enumerate(svc.loans) if i % 30 == 0 and Decimal(svc.loans[l]["outstanding_principal_inr"]) > 0]
    r = run(sample)
    assert r["problems"] == [] and r["tried"] > 0 and r["accepted"] + r["all_flagged"] == r["decisions"]
    assert r["demo"]["DC07"].startswith("put the money into LN00009")  # the 20.45% personal loan first
