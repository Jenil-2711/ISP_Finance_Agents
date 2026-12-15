"""The engine as tools an agent may call (plan item 2.7).

Every tool takes IDs and plain numbers, checks them against a strict schema, and returns what the
engine calculated. No tool moves money, applies for or switches a loan: they only calculate.
Each tool names the skill it carries out.
"""

from decimal import Decimal

from .loan_math import emi
from .service import LoanPilotService
from .tools import Tool, ToolRegistry

ID = {"type": "string"}
LOAN = {"type": "object", "properties": {"loan_id": {**ID, "description": "e.g. LN00001"}}, "required": ["loan_id"], "additionalProperties": False}
BORROWER = {"type": "object", "properties": {"borrower_id": {**ID, "description": "e.g. B0001"}}, "required": ["borrower_id"], "additionalProperties": False}


def _d(x) -> Decimal:
    return Decimal(str(x))


def build_registry(svc: LoanPilotService | None = None) -> ToolRegistry:
    svc = svc or LoanPilotService()

    def calculate_emi(principal, annual_rate_pct, months):
        return {"emi": emi(_d(principal), _d(annual_rate_pct), months)}

    T = Tool
    return ToolRegistry([
        T("calculate_emi", "EMI for a principal, annual rate (%) and tenure in months.",
          {"type": "object", "properties": {"principal": {"type": "number", "minimum": 1}, "annual_rate_pct": {"type": "number", "minimum": 0, "maximum": 36},
                                            "months": {"type": "integer", "minimum": 1, "maximum": 480}},
           "required": ["principal", "annual_rate_pct", "months"], "additionalProperties": False}, calculate_emi, "08 calculate-emi"),
        T("get_borrower_overview", "A borrower's income, expenses, savings, credit score, open loans and EMI burden.", BORROWER, svc.borrower_overview, "07 build-borrower-profile, 12 check-affordability"),
        T("get_loan_overview", "Where a loan stands today: rate, EMI, balance, months left, and its rule category.", LOAN, svc.loan_overview, "20 report-loan-status, 05 classify-loan-for-rules"),
        T("check_rules", "The prepayment and foreclosure charges and lock-in the RBI rules allow for this loan, with each rule's verification status.", LOAN, svc.rules_for_loan, "37 check-prepayment-charge-rules, 38 flag-rule-breaches"),
        T("replan_rate_change", "Options after a rate change: keep the EMI, keep the end date, a mix, or switch to fixed.",
          {"type": "object", "properties": {"loan_id": ID, "target_months": {"type": "integer", "minimum": 1, "maximum": 480}, "fixed_rate_pct": {"type": "number", "minimum": 0, "maximum": 36}},
           "required": ["loan_id"], "additionalProperties": False},
          lambda loan_id, target_months=None, fixed_rate_pct=None: svc.rate_change_options(loan_id, target_months, None if fixed_rate_pct is None else _d(fixed_rate_pct)), "21 replan-rate-change"),
        T("replan_part_prepayment", "What a part-prepayment does: keep the EMI and shorten the loan, or keep the tenure and lower the EMI, after any allowed charge.",
          {"type": "object", "properties": {"loan_id": ID, "amount": {"type": "number", "minimum": 1}}, "required": ["loan_id", "amount"], "additionalProperties": False},
          lambda loan_id, amount: svc.part_prepayment(loan_id, _d(amount)), "22 replan-part-prepayment"),
        T("compare_prepay_vs_invest", "Prepaying a bonus versus investing it. The assumed return must come from the person and is always shown.",
          {"type": "object", "properties": {"loan_id": ID, "amount": {"type": "number", "minimum": 1}, "annual_return_pct": {"type": "number", "minimum": 0, "maximum": 36},
                                            "return_basis": {"type": "string", "enum": ["before tax", "after tax"]}},
           "required": ["loan_id", "amount", "annual_return_pct", "return_basis"], "additionalProperties": False},
          lambda loan_id, amount, annual_return_pct, return_basis: svc.prepay_or_invest(loan_id, _d(amount), _d(annual_return_pct), return_basis), "23 compare-prepay-vs-invest"),
        T("run_standard_scenarios", "The standard what-if set (benchmark +-0.25/0.50 points, income -20%, EMI +10%) run through the engine and compared side by side.", LOAN,
          svc.scenario_table, "29 build-scenario-set, 30 run-scenarios, 31 compare-scenarios"),
        T("scan_better_offers", "Balance-transfer offers that save money after all switching costs and pass the break-even check (best three).",
          {"type": "object", "properties": {"loan_id": ID, "top": {"type": "integer", "minimum": 1, "maximum": 10}}, "required": ["loan_id"], "additionalProperties": False},
          svc.better_offers, "18 scan-better-offers, 32-34 refinance maths"),
        T("prioritise_prepayment", "Which of a borrower's loans to pay down first with a given amount, ranked by yearly return after charges.",
          {"type": "object", "properties": {"borrower_id": ID, "amount": {"type": "number", "minimum": 1}}, "required": ["borrower_id", "amount"], "additionalProperties": False},
          lambda borrower_id, amount: svc.prepayment_priority(borrower_id, _d(amount)), "49 prioritise-loan-prepayment"),
        T("replan_income_change", "What a new monthly income means for a borrower's loans: affordability and, if it fell, stretching each loan; if it rose, raising the EMI.",
          {"type": "object", "properties": {"borrower_id": ID, "new_monthly_income": {"type": "number", "minimum": 1}}, "required": ["borrower_id", "new_monthly_income"], "additionalProperties": False},
          lambda borrower_id, new_monthly_income: svc.income_change(borrower_id, _d(new_monthly_income)), "24 replan-income-drop, 25 replan-income-rise"),
    ])
