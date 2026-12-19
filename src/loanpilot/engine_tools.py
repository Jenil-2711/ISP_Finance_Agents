"""The engine as tools an agent may call (plan item 2.7).

Every tool takes IDs and plain numbers, checks them against a strict schema, and returns what the
engine calculated. No tool moves money, applies for or switches a loan: they only calculate.
Each tool names the skill it carries out.
"""

from decimal import Decimal

from .loan_math import emi
from dataclasses import replace
from datetime import date

from .service import LoanPilotService
from .skills import list_skills, load_skill
from .tools import Tool, ToolRegistry

ID = {"type": "string"}
LOAN = {"type": "object", "properties": {"loan_id": {**ID, "description": "e.g. LN00001"}}, "required": ["loan_id"], "additionalProperties": False}
BORROWER = {"type": "object", "properties": {"borrower_id": {**ID, "description": "e.g. B0001"}}, "required": ["borrower_id"], "additionalProperties": False}


# Tools that return our own repository text (the skills): not screened for hidden instructions, because that text is ours.
TRUSTED_TEXT_TOOLS = {"list_skills", "read_skill"}

# The "output" line of each tool card: what comes back, in one sentence.
RETURNS = {
    "calculate_emi": "the monthly EMI in rupees.",
    "get_borrower_overview": "income, expenses, savings, credit score, open loans, EMI share of income, spare money and an affordability status.",
    "get_loan_overview": "type, lender, current rate, EMI, balance, months left, interest paid so far, and the rule category.",
    "check_rules": "the part-prepayment and foreclosure charge the rules allow (a percentage), the lock-in end date, and each rule with its verification status.",
    "replan_rate_change": "up to four options (keep the EMI, keep the end date, a mix, switch to fixed), each with EMI, months left, total interest and affordability.",
    "replan_part_prepayment": "the new EMI or months left after a part-prepayment, the charge, and the interest saved.",
    "compare_prepay_vs_invest": "the value of prepaying against the value of investing at the person's expected return, and the difference.",
    "run_standard_scenarios": "the base case and each scenario (benchmark moves, income drop, EMI rise): EMI, months, total interest, the change from base, and affordability.",
    "run_custom_scenario": "the base case and the one what-if the person named (a benchmark move from a date, an EMI change, an income change): EMI, months, total interest, the change from base, and affordability.",
    "scan_better_offers": "the best balance-transfer offers that pass the break-even and margin checks, with switching costs, or the reason none do.",
    "prioritise_prepayment": "the person's loans ranked by yearly return of paying each down, after charges, and loans left out with the reason.",
    "replan_income_change": "for a drop: affordability before and after and the effect of stretching each loan; for a rise: the effect of raising each EMI.",
    "list_skills": "every skill's number, name, description, who does it, and whether tested code exists.",
    "read_skill": "the full text of one skill: inputs, fixed steps, output, and when to stop.",
    "get_linked_rate": "the benchmark, spread, and the rate the loan was sanctioned at.",
    "get_loan_total_cost": "months, moratorium interest, interest in the schedule, total interest, and the total cost including fees and GST.",
    "compare_loan_offers": "up to five offers, cheapest total cost first, with rate, EMI, fees, total cost and a teaser flag, and why others were dropped.",
    "solve_tenure_for_emi": "the months an EMI takes to repay the loan.",
    "solve_amount_for_emi": "the largest loan an EMI budget can carry.",
    "detect_benchmark_changes": "up to the latest changes (newest first), with old and new value, change in points, and how many open loans each reaches.",
    "get_next_reset": "the current rate, the last reset date, the next reset date, and the rate it will get.",
    "detect_life_events": "the borrower's income changes, bonuses and part-prepayments since the date.",
    "get_minimum_emi": "the current EMI, the minimum EMI that repays within the maximum tenure, and whether it must be raised.",
    "get_moratorium_interest": "the interest added to the loan during the moratorium (zero if none).",
    "check_same_lender_repricing": "the lender's repo-linked rate, break-even, and margin result, using the fee the person gave.",
    "should_raise_refinance_alert": "true or false: whether to raise an alert (never when there is no saving).",
}


def _d(x) -> Decimal:
    d = Decimal(str(x))
    return d.quantize(Decimal(1)) if d == d.to_integral_value() else d  # 100000.0 (a JSON number) is the same money as 100000: no stray ".0" in what is shown


def build_registry(svc: LoanPilotService | None = None) -> ToolRegistry:
    svc = svc or LoanPilotService()
    # the registry keeps its service, so the API can record what the person tells us (fees, expected returns)

    def calculate_emi(principal, annual_rate_pct, months):
        return {"emi": emi(_d(principal), _d(annual_rate_pct), months)}

    def skills_list():
        return {"skills": [{"number": h.number, "name": h.name, "description": h.description, "done_by": h.done_by, "has_code": h.has_code} for h in list_skills()]}

    T = Tool
    reg = ToolRegistry([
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
        T("replan_part_prepayment", "What a part-prepayment does: keep the EMI and shorten the loan, or keep the tenure and lower the EMI, after any allowed charge. The amount is all the money the person spends: the charge is taken out of it.",
          {"type": "object", "properties": {"loan_id": ID, "amount": {"type": "number", "minimum": 1}}, "required": ["loan_id", "amount"], "additionalProperties": False},
          lambda loan_id, amount: svc.part_prepayment(loan_id, _d(amount)), "22 replan-part-prepayment"),
        T("compare_prepay_vs_invest", "Prepaying a bonus versus investing it. The expected return comes from the person, not from you: if they have not given it, this refuses and you must ask them.",
          {"type": "object", "properties": {"loan_id": ID, "amount": {"type": "number", "minimum": 1}}, "required": ["loan_id", "amount"], "additionalProperties": False},
          lambda loan_id, amount: svc.prepay_or_invest(loan_id, _d(amount)), "23 compare-prepay-vs-invest"),
        T("run_standard_scenarios", "The standard what-if set (benchmark +-0.25/0.50 points, income -20%, EMI +10%) run through the engine and compared side by side.", LOAN,
          svc.scenario_table, "29 build-scenario-set, 30 run-scenarios, 31 compare-scenarios"),
        T("run_custom_scenario", "ONE what-if the PERSON named, run through the engine beside the base case: a benchmark move in points from a date (floating loans), an EMI change as a percentage or in rupees, an income change as a percentage. Give only what the person gave; you cannot choose the numbers.",
          {"type": "object", "properties": {"loan_id": ID, "benchmark_shift_pct": {"type": "number", "minimum": -5, "maximum": 5}, "from_date": {"type": "string"},
                                            "emi_change_pct": {"type": "number", "minimum": -50, "maximum": 200}, "emi_change_inr": {"type": "number", "minimum": -1000000, "maximum": 1000000},
                                            "income_change_pct": {"type": "number", "minimum": -90, "maximum": 500}},
           "required": ["loan_id"], "additionalProperties": False},
          lambda loan_id, benchmark_shift_pct=None, from_date=None, emi_change_pct=None, emi_change_inr=None, income_change_pct=None: svc.custom_scenario(
              loan_id, *(None if v is None else _d(v) for v in (benchmark_shift_pct,)), None if from_date is None else date.fromisoformat(from_date),
              *(None if v is None else _d(v) for v in (emi_change_pct, emi_change_inr, income_change_pct))),
          "29 build-scenario-set, 30 run-scenarios, 31 compare-scenarios"),
        T("scan_better_offers", "Balance-transfer offers that save money after all switching costs and pass the break-even check (best three).",
          {"type": "object", "properties": {"loan_id": ID, "top": {"type": "integer", "minimum": 1, "maximum": 10}}, "required": ["loan_id"], "additionalProperties": False},
          svc.better_offers, "18 scan-better-offers, 32-34 refinance maths"),
        T("prioritise_prepayment", "Which of a borrower's loans to pay down first with a given amount, ranked by yearly return after charges.",
          {"type": "object", "properties": {"borrower_id": ID, "amount": {"type": "number", "minimum": 1}}, "required": ["borrower_id", "amount"], "additionalProperties": False},
          lambda borrower_id, amount: svc.prepayment_priority(borrower_id, _d(amount)), "49 prioritise-loan-prepayment"),
        T("replan_income_change", "What a new monthly income means for a borrower's loans: affordability and, if it fell, stretching each loan; if it rose, raising the EMI.",
          {"type": "object", "properties": {"borrower_id": ID, "new_monthly_income": {"type": "number", "minimum": 1}}, "required": ["borrower_id", "new_monthly_income"], "additionalProperties": False},
          lambda borrower_id, new_monthly_income: svc.income_change(borrower_id, _d(new_monthly_income)), "24 replan-income-drop, 25 replan-income-rise"),
        T("list_skills", "The short header of every skill: number, name, what it is for, who does it. Read this first to decide which skill you need.",
          {"type": "object", "properties": {}, "additionalProperties": False}, skills_list, "skill loader"),
        T("read_skill", "The full steps of one skill: its inputs, fixed steps, output and when to stop. Give the skill's name or number.",
          {"type": "object", "properties": {"skill": {"type": "string"}}, "required": ["skill"], "additionalProperties": False},
          lambda skill: {"skill": skill, "text": load_skill(skill)}, "skill loader"),
        T("get_linked_rate", "A loan's benchmark, spread and the rate it was sanctioned at.", LOAN, svc.linked_rate, "06 link-benchmark-rate"),
        T("get_loan_total_cost", "The whole loan from start to end at today's benchmark: total interest, fees and total cost.", LOAN, svc.loan_total_cost, "09 build-amortisation-schedule, 10 calculate-total-cost"),
        T("compare_loan_offers", "Offers for a new loan or a balance transfer, cheapest total cost first (the best five). A teaser offer is flagged.",
          {"type": "object", "properties": {"amount": {"type": "number", "minimum": 1}, "months": {"type": "integer", "minimum": 1, "maximum": 480},
                                            "loan_type": {"type": "string", "enum": ["home", "car", "education", "personal", "business"]},
                                            "credit_score": {"type": "integer", "minimum": 300, "maximum": 900}, "balance_transfer": {"type": "boolean"}},
           "required": ["amount", "months", "loan_type", "credit_score"], "additionalProperties": False},
          lambda amount, months, loan_type, credit_score, balance_transfer=False: svc.compare_new_loan_offers(_d(amount), months, loan_type, credit_score, balance_transfer),
          "13 compare-loan-offers"),
        T("solve_tenure_for_emi", "How many months an EMI takes to repay a loan at a rate.",
          {"type": "object", "properties": {"principal": {"type": "number", "minimum": 1}, "annual_rate_pct": {"type": "number", "minimum": 0, "maximum": 36}, "emi": {"type": "number", "minimum": 1}},
           "required": ["principal", "annual_rate_pct", "emi"], "additionalProperties": False},
          lambda principal, annual_rate_pct, emi: svc.tenure_for(_d(principal), _d(annual_rate_pct), _d(emi)), "11 solve-tenure-or-amount"),
        T("solve_amount_for_emi", "The largest loan an EMI budget can carry over a tenure at a rate.",
          {"type": "object", "properties": {"emi_budget": {"type": "number", "minimum": 1}, "annual_rate_pct": {"type": "number", "minimum": 0, "maximum": 36}, "months": {"type": "integer", "minimum": 1, "maximum": 480}},
           "required": ["emi_budget", "annual_rate_pct", "months"], "additionalProperties": False},
          lambda emi_budget, annual_rate_pct, months: svc.amount_for(_d(emi_budget), _d(annual_rate_pct), months), "11 solve-tenure-or-amount"),
        T("detect_benchmark_changes", "The latest changes (newest first, at most 20 by default) in the repo rate, MCLR or a lender's reference rate between two dates (YYYY-MM-DD), and how many open loans each reaches.",
          {"type": "object", "properties": {"since": {"type": "string"}, "until": {"type": "string"}, "limit": {"type": "integer", "minimum": 1, "maximum": 50}}, "required": ["since"], "additionalProperties": False},
          lambda since, until=None, limit=20: svc.benchmark_moves(date.fromisoformat(since), None if until is None else date.fromisoformat(until), limit), "15 detect-benchmark-change"),
        T("get_next_reset", "When a floating loan's rate last reset, when it resets next, and the rate it will get (benchmarks held at today's value).", LOAN, svc.reset_info, "16 calculate-next-reset-rate"),
        T("detect_life_events", "Income changes, bonuses and part-prepayments of a borrower since a date (YYYY-MM-DD).",
          {"type": "object", "properties": {"borrower_id": ID, "since": {"type": "string"}}, "required": ["borrower_id", "since"], "additionalProperties": False},
          lambda borrower_id, since: svc.life_events(borrower_id, date.fromisoformat(since)), "17 detect-life-events"),
        T("get_minimum_emi", "The smallest EMI that repays the loan within its maximum tenure at the rate for the next period, and whether the current EMI is too low.", LOAN, svc.minimum_emi_for, "26 enforce-minimum-emi"),
        T("get_moratorium_interest", "The interest that built up during an education loan's moratorium and was added to the loan.", LOAN, svc.moratorium, "27 calculate-moratorium-interest"),
        T("check_same_lender_repricing", "Whether moving an MCLR loan to the same lender's repo-linked rate pays. It uses the conversion fee the PERSON gave; if they have not given it, this refuses and you must ask them. You cannot supply the fee.", LOAN,
          svc.repricing, "35 check-same-lender-repricing"),
        T("should_raise_refinance_alert", "Whether to raise an alert again after the borrower declined one: only if the monthly saving grew by more than 20%.",
          {"type": "object", "properties": {"monthly_saving_now": {"type": "number", "minimum": 0}, "saving_when_declined": {"type": "number", "minimum": 0}}, "required": ["monthly_saving_now"], "additionalProperties": False},
          lambda monthly_saving_now, saving_when_declined=None: svc.alert_worthwhile(_d(monthly_saving_now), None if saving_when_declined is None else _d(saving_when_declined)),
          "19 raise-refinance-alert"),
    ])
    for name, tool in list(reg._tools.items()):  # fill in each card's output line
        reg._tools[name] = replace(tool, returns=RETURNS[name], trusted_text=name in TRUSTED_TEXT_TOOLS)
    reg.service = svc
    return reg
