"""Refinance Monitor, "done when": every verdict equals an independent check, and DC01, DC02 and DC06 give what the role card says.

The full sweep over every open loan is `python -m loanpilot.agents.refinance_monitor.monitor_eval` (about 40 seconds); this runs the demo
loans, a loan in its lock-in, an MCLR loan, and a spread of loans, with a scripted stand-in for the AI.
"""

from decimal import Decimal

from loanpilot.service import LoanPilotService


def test_the_demo_loans_and_a_spread_of_loans_equal_the_independent_check():
    from loanpilot.agents.refinance_monitor.monitor_eval import run
    svc = LoanPilotService()
    sample = ["LN00001", "LN00002", "LN00006", "LN00011", "LN00013"] + [l for i, l in enumerate(svc.loans) if i % 30 == 0 and Decimal(svc.loans[l]["outstanding_principal_inr"]) > 0]
    r = run(sample)
    assert r["problems"] == [] and r["handed"] == []
    assert r["demo"]["DC01"][0] == "Switch" and r["demo"]["DC02"][0] == "Stay" and r["demo"]["DC06"][0] == "Stay" and "teaser offer" in r["demo"]["DC06"][2]
    assert r["counts"].get("Wait", 0) >= 1 and r["asked_fee"] >= 1  # the lock-in loan and the MCLR loan were in the sample
