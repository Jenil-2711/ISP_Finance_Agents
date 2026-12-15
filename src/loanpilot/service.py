"""The data and the engine behind one object, so an agent can ask about a loan by its ID.

Agents never hold raw tables. They name a borrower or loan; this service looks it up, builds the
rule-checked position and calls the engine. It adds no calculation of its own.
"""

from dataclasses import dataclass, field, replace
from datetime import date
from decimal import Decimal

from .dataset.config import AS_OF
from .dataset.io import DATA_V1, contract_from_row, load_rate_source, prepayments_by_loan, read_csv
from .engine import (
    Position, PlanningRates, affordability, compare_scenarios, loan_status, position_from_row, prepay_vs_invest,
    prioritise_prepayment, replan_income_drop, replan_income_rise, replan_part_prepayment, replan_rate_change, run_scenarios,
    scan_offers, standard_scenarios,
)
from .profile import BorrowerProfile, build_profile
from .rules import allowed_terms, classify

TABLES = ["loans", "borrowers", "loan_offers", "lenders", "pricing_adjustments", "life_events"]


class NotFound(ValueError):
    pass


@dataclass
class LoanPilotService:
    as_of: date = AS_OF
    folder: object = DATA_V1
    t: dict = field(init=False, repr=False)

    def __post_init__(self):
        self.t = {n: read_csv(self.folder / f"{n}.csv") for n in TABLES}
        self.base_rates = load_rate_source(self.folder)
        self.rates = PlanningRates(self.base_rates, self.as_of)
        self.loans = {r["loan_id"]: r for r in self.t["loans"]}
        self.borrowers = {b["borrower_id"]: b for b in self.t["borrowers"]}
        self.lender_type = {l["lender_id"]: l["lender_type"] for l in self.t["lenders"]}
        self.lender_name = {l["lender_id"]: l.get("lender_name", l["lender_id"]) for l in self.t["lenders"]}
        self.prepayments = prepayments_by_loan(self.t["life_events"])
        self.premiums = {(p["lender_type"], p["credit_score_band"]): Decimal(p["premium_pct"]) for p in self.t["pricing_adjustments"]}

    # ---------------------------------------------------------------- lookups
    def loan_row(self, loan_id: str) -> dict:
        if loan_id not in self.loans:
            raise NotFound(f"there is no loan {loan_id}")
        return self.loans[loan_id]

    def borrower_row(self, borrower_id: str) -> dict:
        if borrower_id not in self.borrowers:
            raise NotFound(f"there is no borrower {borrower_id}")
        return self.borrowers[borrower_id]

    def position(self, loan_id: str) -> Position:
        row = self.loan_row(loan_id)
        return position_from_row(row, self.rates, self.as_of, self.prepayments.get(loan_id, []), lender_type=self.lender_type[row["lender_id"]])

    def profile(self, borrower_id: str, income: Decimal | None = None) -> BorrowerProfile:
        return build_profile(self.borrower_row(borrower_id), self.t["loans"], income)

    def positions_of(self, borrower_id: str) -> dict[str, Position]:
        out = {}
        for r in self.t["loans"]:
            if r["borrower_id"] == borrower_id and Decimal(r["outstanding_principal_inr"]) > 0:
                out[r["loan_id"]] = self.position(r["loan_id"])
        return out

    def borrower_of(self, loan_id: str) -> str:
        return self.loan_row(loan_id)["borrower_id"]

    # ---------------------------------------------------------------- what the tools call
    def borrower_overview(self, borrower_id: str) -> dict:
        p = self.profile(borrower_id)
        return {
            "borrower_id": borrower_id, "employment_type": p.employment_type, "monthly_net_income": p.monthly_net_income,
            "monthly_expenses": p.monthly_expenses, "liquid_savings": p.liquid_savings, "credit_score": p.credit_score,
            "credit_score_band": p.credit_score_band, "total_emi": p.total_emi, "emi_share_pct": p.emi_share_pct,
            "spare_money": p.spare_money, "loans": p.loans, "affordability": affordability(p),
        }

    def loan_overview(self, loan_id: str) -> dict:
        row = self.loan_row(loan_id)
        contract = contract_from_row(row)
        status = loan_status(contract, self.base_rates, self.as_of, self.as_of, self.prepayments.get(loan_id, []))
        cat = classify(row, self.lender_type[row["lender_id"]])
        return {
            "loan_id": loan_id, "borrower_id": row["borrower_id"], "loan_type": row["loan_type"], "rate_type": row["rate_type"],
            "lender_id": row["lender_id"], "lender_type": self.lender_type[row["lender_id"]], "sanction_date": row["sanction_date"],
            "sanctioned_amount": row["sanctioned_amount_inr"], "status": status, "rule_category": cat.label,
        }

    def rules_for_loan(self, loan_id: str) -> dict:
        row = self.loan_row(loan_id)
        lt = self.lender_type[row["lender_id"]]
        return {"loan_id": loan_id, "category": classify(row, lt).label, "allowed": allowed_terms(row, lt)}

    def rate_change_options(self, loan_id: str, target_months: int | None = None, fixed_rate_pct: Decimal | None = None) -> dict:
        pos = self.position(loan_id)
        prof = self.profile(pos_borrower := self.borrower_of(loan_id))
        return {"loan_id": loan_id, "borrower_id": pos_borrower, "options": replan_rate_change(pos, self.rates, target_months, fixed_rate_pct, profile=prof)}

    def part_prepayment(self, loan_id: str, amount: Decimal) -> dict:
        return {"loan_id": loan_id, "plan": replan_part_prepayment(self.position(loan_id), self.rates, amount)}

    def prepay_or_invest(self, loan_id: str, amount: Decimal, annual_return_pct: Decimal, return_basis: str) -> dict:
        b = self.borrower_row(self.borrower_of(loan_id))
        return {"loan_id": loan_id, "comparison": prepay_vs_invest(
            self.position(loan_id), self.rates, amount, annual_return_pct, return_basis, Decimal(b["liquid_savings_inr"]))}

    def scenario_table(self, loan_id: str) -> dict:
        pos = self.position(loan_id)
        prof = self.profile(self.borrower_of(loan_id))
        scenarios = standard_scenarios(self.loan_row(loan_id)["rate_type"], self.as_of)
        return {"loan_id": loan_id, "rows": compare_scenarios(run_scenarios(pos, self.base_rates, self.as_of, scenarios, prof))}

    def better_offers(self, loan_id: str, top: int = 3) -> dict:
        b = self.borrower_row(self.borrower_of(loan_id))
        scan = scan_offers(self.position(loan_id), self.base_rates, self.as_of, int(b["credit_score"]), self.t["loan_offers"], self.lender_type, self.premiums)
        return {"loan_id": loan_id, "scan": replace(scan, candidates=scan.candidates[:top])}

    def prepayment_priority(self, borrower_id: str, amount: Decimal) -> dict:
        choices, skipped = prioritise_prepayment(self.positions_of(borrower_id), self.rates, amount)
        return {"borrower_id": borrower_id, "ranked": choices, "skipped": skipped}

    def income_change(self, borrower_id: str, new_monthly_income: Decimal) -> dict:
        old = self.profile(borrower_id)
        new = self.profile(borrower_id, new_monthly_income)
        positions = self.positions_of(borrower_id)
        if new_monthly_income < old.monthly_net_income:
            return {"borrower_id": borrower_id, "direction": "drop", "plan": replan_income_drop(old, new, positions, self.rates)}
        return {"borrower_id": borrower_id, "direction": "rise", "options": {
            lid: replan_income_rise(p, self.rates, profile=new) for lid, p in positions.items()}}
