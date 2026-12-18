"""Explainer, "done when": no explanation reaches the person unless every figure matches the engine (role card; plan item 4.5).

The full sweep over every open loan is `python -m loanpilot.agents.explainer.explainer_eval` (about 40 seconds); this runs the demo loans and a
spread of loans, with a scripted stand-in for the AI, and tries a corrupted text on every one.
"""

from decimal import Decimal

from loanpilot.service import LoanPilotService


def test_the_demo_loans_and_a_spread_of_loans_show_only_the_engines_figures_and_refuse_every_corrupted_text():
    from loanpilot.agents.explainer.explainer_eval import run
    svc = LoanPilotService()
    sample = ["LN00001", "LN00002", "LN00005", "LN00006", "LN00010", "LN00011", "LN00013"] + [l for i, l in enumerate(svc.loans) if i % 40 == 0 and Decimal(svc.loans[l]["outstanding_principal_inr"]) > 0]
    r = run(sample, adversarial_every=1)
    assert r["problems"] == [] and r["explained"] >= len(sample) and r["loans"] == len(sample)
    assert r["with_rule_notes"] >= 1  # LN00010 (DC08) carries the Planner's real rule-breach note: the case the first version could not explain
    assert r["figures"] >= 4 * len(sample) and r["adversarial"] >= 8 * len(sample)  # every case, every kind of corruption
