"""LoanPilot calculation engine: every number the agents use comes from here.

Each function carries out one skill in `skills/` (the skill's SKILL.md names it).
"""

from .affordability import FLAGGED, NOT_AFFORDABLE, OK, STRETCHED, STRETCHED_EMI_SHARE_PCT, Affordability, affordability
from .benchmark import LinkedRate, link_benchmark
from .chartdata import balance_series, breakeven_curve, emi_vs_tenure, interest_principal_series, scenario_series
from .errors import MustHandOver
from .costs import TotalCost, processing_fee, total_cost
from .monitor import (
    BenchmarkChange, LifeEvent, RefinanceCandidate, ResetInfo, ScanResult, benchmark_changes, new_events, next_reset, scan_offers,
)
from .offers import OfferComparison, OfferResult, compare_offers
from .position import Position, RunOff, emi_to_finish_in, minimum_emi, return_on_prepayment, next_period_rate, position_at, position_from_row, run_off
from .rate_paths import BenchmarkShift, PlanningRates
from ..simulation import moratorium_interest  # skill 27
from .schedule import Schedule, ScheduleRow, constant_rate_schedule, schedule
from .refinance import BreakEven, Margin, Repricing, SwitchingCost, same_lender_repricing, break_even, break_even_margin, should_alert, switching_cost
from .refinance import NEGOTIATE_SHARE_PCT, prefer_same_lender, saving_after_cost
from .replan import (
    IncomeDropPlan, Option, PrepaymentChoice, PrepaymentPlan, PrepayVsInvest, prepay_vs_invest,
    prioritise_prepayment, replan_income_drop, replan_income_rise, replan_part_prepayment, replan_rate_change,
)
from .scenarios import Scenario, ScenarioResult, ScenarioRow, compare_scenarios, run_scenarios, standard_scenarios
from .status import LoanStatus, loan_status
from .solve import max_principal, tenure_for_emi

__all__ = [
    "MustHandOver",
    "balance_series", "breakeven_curve", "emi_vs_tenure", "interest_principal_series", "scenario_series",
    "FLAGGED", "NOT_AFFORDABLE", "OK", "STRETCHED", "STRETCHED_EMI_SHARE_PCT", "Affordability", "affordability", "TotalCost", "processing_fee", "total_cost", "OfferComparison",
    "OfferResult", "compare_offers", "BenchmarkShift", "PlanningRates", "Schedule", "ScheduleRow",
    "constant_rate_schedule", "schedule", "max_principal", "tenure_for_emi", "Position", "RunOff", "emi_to_finish_in", "minimum_emi", "return_on_prepayment",
    "next_period_rate", "position_at", "position_from_row", "run_off", "moratorium_interest", "IncomeDropPlan", "Option",
    "PrepaymentChoice", "PrepaymentPlan", "PrepayVsInvest", "prepay_vs_invest", "prioritise_prepayment",
    "replan_income_drop", "replan_income_rise", "replan_part_prepayment", "replan_rate_change", "Scenario",
    "ScenarioResult", "ScenarioRow", "compare_scenarios", "run_scenarios", "standard_scenarios", "LinkedRate",
    "link_benchmark", "BenchmarkChange", "LifeEvent", "RefinanceCandidate", "ResetInfo", "ScanResult",
    "benchmark_changes", "new_events", "next_reset", "scan_offers", "BreakEven", "Margin", "SwitchingCost", "break_even",
    "break_even_margin", "should_alert", "switching_cost", "Repricing", "same_lender_repricing", "LoanStatus", "loan_status",
]
