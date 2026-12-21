"""The data and the engine behind one object, so an agent can ask about a loan by its ID.

Agents never hold raw tables. They name a borrower or loan; this service looks it up, builds the
rule-checked position and calls the engine. It adds no calculation of its own.
"""

import copy
from dataclasses import dataclass, field, replace
from datetime import date
from decimal import Decimal

from .dataset.config import AS_OF
from .dataset.io import DATA_V1, contract_from_row, load_rate_source, prepayments_by_loan, read_csv
from .engine import (
    benchmark_changes, compare_offers, link_benchmark, max_principal, minimum_emi, moratorium_interest, new_events, next_period_rate, next_reset,
    same_lender_repricing, should_alert, tenure_for_emi, total_cost,
    balance_series, breakeven_curve, emi_vs_tenure, interest_principal_series, scenario_series, schedule,
    Position, PlanningRates, affordability, compare_scenarios, loan_status, position_from_row, prepay_vs_invest,
    prioritise_prepayment, replan_income_drop, replan_income_rise, replan_part_prepayment, replan_rate_change, run_scenarios,
    scan_offers, standard_scenarios,
)
from .engine import Scenario
from .engine.market_move import MarketMove, ShiftedRateSource
from .simulation import MAX_TENURE_MONTHS
from .profile import BorrowerProfile, build_profile
from .dates import add_months
from .missing import MissingInformation
from .money import inr
from .rules import LENDER_LAYERS, RULES, allowed_terms, classify, find_breaches

TABLES = ["loans", "borrowers", "loan_offers", "lenders", "pricing_adjustments", "life_events", "benchmark_rates", "lender_internal_rates", "rate_table"]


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
        self.person_facts: dict[tuple[str, str], object] = {}  # values only the person can give (ADR 0001): never filled in by an agent
        self.premiums = {(p["lender_type"], p["credit_score_band"]): Decimal(p["premium_pct"]) for p in self.t["pricing_adjustments"]}
        self.market_move: MarketMove | None = None  # a move from verified news, set only on a copy for one case (with_market_move)

    def with_market_move(self, move: MarketMove) -> "LoanPilotService":
        """A copy of this service in which the engine applies a market move found in verified news (the news search engine).

        Only this copy sees the move, so one case can look at the news while every other screen and case keeps the data as it is.
        The person's own facts are shared with the original, so a fee the person gives counts everywhere."""
        if self.market_move is not None:
            raise ValueError("this service already carries a market move")
        other = copy.copy(self)
        other.base_rates = ShiftedRateSource(self.base_rates, move)
        other.rates = PlanningRates(other.base_rates, self.as_of)
        other.market_move = move
        return other

    def _fixed_move(self) -> Decimal:
        return self.market_move.fixed_offer_move if self.market_move else Decimal(0)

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

    def rules_panel(self, loan_id: str) -> dict:
        """Everything the rules panel (screen 10) shows about one loan, from the rules code: the category, what the rules allow, what the
        contract says, the contract terms the rules do not allow (flags for the person, not legal findings) and every rule with how sure we are."""
        row = self.loan_row(loan_id)
        lt = self.lender_type[row["lender_id"]]
        allowed = allowed_terms(row, lt)
        breaches = find_breaches(row, lt)
        used = {r.rule_id for r in allowed.rules} | {b.rule.rule_id for b in breaches}
        return {
            "loan_id": loan_id, "category": classify(row, lt).label, "lender_id": row["lender_id"], "lender_type": lt, "nbfc_layer": LENDER_LAYERS.get(row["lender_id"]),
            "allowed": allowed,
            "contract": {"part_prepayment_charge_pct": row["part_prepayment_charge_pct"] or "0", "foreclosure_charge_pct": row["foreclosure_charge_pct"] or "0",
                         "lock_in_months": row["lock_in_months"] or "0"},
            "breaches": [{"rule_id": b.rule.rule_id, "term": b.term, "detail": b.detail, "status": b.rule.status} for b in breaches],
            "rules": [{"rule_id": r.rule_id, "text": r.text, "status": r.status, "used_for_this_loan": r.rule_id in used} for r in RULES.values()],
        }

    def rate_change_options(self, loan_id: str, target_months: int | None = None, fixed_rate_pct: Decimal | None = None) -> dict:
        pos = self.position(loan_id)
        prof = self.profile(pos_borrower := self.borrower_of(loan_id))
        return {"loan_id": loan_id, "borrower_id": pos_borrower, "options": replan_rate_change(pos, self.rates, target_months, fixed_rate_pct, profile=prof)}

    def part_prepayment(self, loan_id: str, amount: Decimal) -> dict:
        """What a part-prepayment does. If the amount is more than the borrower's liquid savings, the two prepayment options are
        marked "not affordable": the money is not there. (Not prepaying is always possible, so it is never marked.)"""
        plan = replan_part_prepayment(self.position(loan_id), self.rates, amount)
        savings = Decimal(self.borrower_row(self.borrower_of(loan_id))["liquid_savings_inr"])
        if amount > savings:
            note = f"The amount is more than the liquid savings of {inr(savings)}."
            plan = replace(plan,
                           reduce_tenure=replace(plan.reduce_tenure, affordability="not affordable", note=(plan.reduce_tenure.note + " " + note).strip()),
                           reduce_emi=replace(plan.reduce_emi, affordability="not affordable", note=(plan.reduce_emi.note + " " + note).strip()))
        return {"loan_id": loan_id, "plan": plan}

    # ---------------------------------------------------------------- values only the person can give (ADR 0001)
    def give_conversion_fee(self, loan_id: str, fee: Decimal) -> None:
        """The person tells us the fee their lender charges to move this loan to repo-linked pricing."""
        self.loan_row(loan_id)
        if fee < 0:
            raise ValueError("the fee cannot be negative")
        self.person_facts[("conversion_fee", loan_id)] = fee

    def give_investment_return(self, borrower_id: str, annual_return_pct: Decimal, return_basis: str) -> None:
        """The person tells us the return they would expect from investing, and whether it is before or after tax."""
        self.borrower_row(borrower_id)
        if return_basis not in ("before tax", "after tax") or not Decimal(0) <= annual_return_pct <= Decimal(36):
            raise ValueError("the return must be between 0% and 36%, before tax or after tax")
        self.person_facts[("investment_return", borrower_id)] = (annual_return_pct, return_basis)

    def prepay_or_invest(self, loan_id: str, amount: Decimal) -> dict:
        """Prepay or invest. The assumed return must be one the person gave: it is never chosen here or by an agent."""
        borrower_id = self.borrower_of(loan_id)
        given = self.person_facts.get(("investment_return", borrower_id))
        if given is None:
            raise MissingInformation("the return you expect from investing, and whether it is before or after tax",
                                     "I cannot compare prepaying with investing without it. Please ask the person; never assume it.")
        pct, basis = given
        b = self.borrower_row(borrower_id)
        return {"loan_id": loan_id, "assumed_return_pct": pct, "return_basis": basis, "comparison": prepay_vs_invest(
            self.position(loan_id), self.rates, amount, pct, basis, Decimal(b["liquid_savings_inr"]))}

    def scenario_table(self, loan_id: str) -> dict:
        pos = self.position(loan_id)
        prof = self.profile(self.borrower_of(loan_id))
        scenarios = standard_scenarios(self.loan_row(loan_id)["rate_type"], self.as_of)
        return {"loan_id": loan_id, "rows": compare_scenarios(run_scenarios(pos, self.base_rates, self.as_of, scenarios, prof))}

    def custom_scenario(self, loan_id: str, benchmark_shift_pct: Decimal | None = None, from_date: date | None = None, emi_change_pct: Decimal | None = None,
                        emi_change_inr: Decimal | None = None, income_change_pct: Decimal | None = None) -> dict:
        """One what-if the person named, side by side with the base case: a benchmark move from a date, an EMI change (a percentage and/or rupees), an income change."""
        given = {k: v for k, v in (("benchmark_shift_pct", benchmark_shift_pct), ("emi_change_pct", emi_change_pct), ("emi_change_inr", emi_change_inr),
                                   ("income_change_pct", income_change_pct)) if v is not None}
        if from_date is not None and benchmark_shift_pct is None:
            raise ValueError("a date only goes with a benchmark move")
        if not given:
            raise ValueError("name at least one change: a benchmark move, an EMI change or an income change")
        row = self.loan_row(loan_id)
        if benchmark_shift_pct is not None and row["rate_type"] != "floating":
            raise ValueError("a benchmark move does not change a fixed-rate loan")
        if from_date is not None and from_date < self.as_of:
            raise ValueError(f"the benchmark move must start on or after {self.as_of.isoformat()}")
        parts = []
        if benchmark_shift_pct is not None:
            parts.append(f"benchmark {benchmark_shift_pct:+} points from {(from_date or self.as_of).isoformat()}")
        if emi_change_pct is not None:
            parts.append(f"EMI {emi_change_pct:+}%")
        if emi_change_inr is not None:
            parts.append(f"EMI {'+' if emi_change_inr >= 0 else '-'}₹{abs(emi_change_inr)}")
        if income_change_pct is not None:
            parts.append(f"income {income_change_pct:+}%")
        sc = Scenario(" and ".join(parts), benchmark_shift_pct=benchmark_shift_pct or Decimal(0),
                      from_date=(from_date or self.as_of) if benchmark_shift_pct is not None else None,
                      emi_change_pct=emi_change_pct or Decimal(0), emi_change_inr=emi_change_inr or Decimal(0), income_change_pct=income_change_pct or Decimal(0))
        pos = self.position(loan_id)
        prof = self.profile(self.borrower_of(loan_id))
        return {"loan_id": loan_id, "rows": compare_scenarios(run_scenarios(pos, self.base_rates, self.as_of, (sc,), prof))}

    def better_offers(self, loan_id: str, top: int = 3) -> dict:
        b = self.borrower_row(self.borrower_of(loan_id))
        scan = scan_offers(self.position(loan_id), self.base_rates, self.as_of, int(b["credit_score"]), self.t["loan_offers"], self.lender_type, self.premiums,
                           self._fixed_move())
        return {"loan_id": loan_id, "scan": replace(scan, candidates=scan.candidates[:top])}

    def prepayment_priority(self, borrower_id: str, amount: Decimal) -> dict:
        choices, skipped = prioritise_prepayment(self.positions_of(borrower_id), self.rates, amount)
        savings = Decimal(self.borrower_row(borrower_id)["liquid_savings_inr"])
        return {"borrower_id": borrower_id, "ranked": choices, "skipped": skipped, "liquid_savings": savings, "within_savings": amount <= savings}

    def income_change(self, borrower_id: str, new_monthly_income: Decimal) -> dict:
        old = self.profile(borrower_id)
        new = self.profile(borrower_id, new_monthly_income)
        positions = self.positions_of(borrower_id)
        if new_monthly_income < old.monthly_net_income:
            return {"borrower_id": borrower_id, "direction": "drop", "plan": replan_income_drop(old, new, positions, self.rates)}
        return {"borrower_id": borrower_id, "direction": "rise", "options": {
            lid: replan_income_rise(p, self.rates, profile=new) for lid, p in positions.items()}}

    # ---------------------------------------------------------------- chart data for the screens (not for the AI)
    def loan_charts(self, loan_id: str) -> dict:
        """Balance, interest against principal and EMI against tenure for one loan: what the loan did and will do.

        Future months use the benchmark held at today's value (stated on the screen), like every other plan.
        The EMI-against-tenure points never go past the maximum tenure the rules allow for the loan type (D-017).
        An education loan's opening balance includes the interest added during its moratorium: that is shown
        separately, and `total_interest` includes it, so the chart and the total cost agree.
        """
        row = self.loan_row(loan_id)
        contract = contract_from_row(row)
        s = schedule(contract, self.rates, self.prepayments.get(loan_id, []))
        pos = self.position(loan_id)
        left = pos.original_tenure_months - pos.emis_paid
        room = MAX_TENURE_MONTHS[pos.loan_type] - pos.emis_paid  # the most months that can still be added
        tenures = sorted({t for t in (left + d for d in (-60, -36, -12, 0, 12, 36, 60)) if 12 <= t <= room} | ({min(left, room)} if room >= 1 else set()))
        return {"loan_id": loan_id, "as_of": self.as_of, "emis_paid": pos.emis_paid,
                "assumption": "Floating rates stay at today's benchmark after today.",
                "sanctioned_amount": contract.sanctioned_amount, "moratorium_interest": s.moratorium_interest, "opening_balance": s.opening_balance,
                "interest_in_schedule": s.total_interest, "total_interest": s.total_interest + s.moratorium_interest,
                "balance": balance_series(s), "interest_principal": interest_principal_series(s),
                "emi_vs_tenure": emi_vs_tenure(pos.balance, pos.last_rate_pct, tenures)}

    def refinance_chart(self, loan_id: str, offer_id: str) -> dict:
        """The break-even curve for one offer on one loan."""
        b = self.borrower_row(self.borrower_of(loan_id))
        scan = scan_offers(self.position(loan_id), self.base_rates, self.as_of, int(b["credit_score"]), self.t["loan_offers"], self.lender_type, self.premiums,
                           self._fixed_move())
        cand = next((c for c in scan.candidates if c.offer_id == offer_id), None)
        if cand is None:
            raise NotFound(f"{offer_id} is not a switch that passes the checks for {loan_id}")
        return {"loan_id": loan_id, "offer_id": offer_id, "new_rate_pct": cand.new_rate_pct,
                **breakeven_curve(self.position(loan_id), self.rates, cand.new_rate_pct, cand.cost.total)}

    def scenario_chart(self, loan_id: str) -> dict:
        return {"loan_id": loan_id, "rows": scenario_series(self.scenario_table(loan_id)["rows"])}

    # ---------------------------------------------------------------- the remaining agent-facing skills
    def linked_rate(self, loan_id: str) -> dict:
        """Skill 06: the loan's benchmark, spread and rate on its sanction date."""
        return {"loan_id": loan_id, "linked": link_benchmark(contract_from_row(self.loan_row(loan_id)).terms, self.base_rates)}

    def loan_total_cost(self, loan_id: str) -> dict:
        """Skills 09 and 10: the whole loan, start to end, at today's benchmark: interest, fees and total cost."""
        row = self.loan_row(loan_id)
        s = schedule(contract_from_row(row), self.rates, self.prepayments.get(loan_id, []))
        cost = total_cost(Decimal(row["sanctioned_amount_inr"]), s, Decimal(row["processing_fee_paid_inr"]))
        return {"loan_id": loan_id, "months": len(s.rows), "moratorium_interest": s.moratorium_interest, "interest_in_schedule": s.total_interest,
                "total_interest": cost.total_interest, "cost": cost}

    def compare_new_loan_offers(self, amount: Decimal, months: int, loan_type: str, credit_score: int, balance_transfer: bool = False, top: int = 5) -> dict:
        """Skill 13: offers for a new loan (or a balance transfer), cheapest total cost first."""
        first = add_months(self.as_of.replace(day=5), 1)
        c = compare_offers(amount=amount, months=months, loan_type=loan_type, balance_transfer=balance_transfer, credit_score=credit_score,
                           on=self.as_of, first_emi=first, offers=self.t["loan_offers"], lender_types=self.lender_type, premiums=self.premiums, rates=self.base_rates,
                           fixed_move_pct=self._fixed_move())
        return {"ranked": c.ranked[:top], "total_eligible": len(c.ranked), "dropped": c.dropped[:10], "assumption": c.assumption}

    def tenure_for(self, principal: Decimal, annual_rate_pct: Decimal, emi: Decimal) -> dict:
        """Skill 11: how many months an EMI takes to repay a loan."""
        return {"months": tenure_for_emi(principal, annual_rate_pct, emi)}

    def amount_for(self, emi_budget: Decimal, annual_rate_pct: Decimal, months: int) -> dict:
        """Skill 11: the largest loan an EMI can carry."""
        return {"max_principal": max_principal(emi_budget, annual_rate_pct, months)}

    def benchmark_moves(self, since: date, until: date | None = None, limit: int = 20) -> dict:
        """Skill 15: the latest benchmark changes between two dates (newest first, at most `limit`), and how many open loans each reaches."""
        until = until or self.as_of
        if since > until:
            raise ValueError("`since` must not be later than `until`")
        all_changes = sorted(benchmark_changes(since, until, self.t["benchmark_rates"], self.t["lender_internal_rates"], self.t["loans"]),
                             key=lambda c: (c.effective_date, c.benchmark_type, c.lender_id or ""), reverse=True)
        m = self.market_move
        news = [{"benchmark_type": bt, "lender_id": None, "effective_date": m.from_date, "change_pct": m.delta_pct, "from_news": True, "source_url": m.source_url,
                 "loans_affected": sum(1 for l in self.t["loans"] if l["rate_type"] == "floating" and l["benchmark_type"] == bt and Decimal(l["outstanding_principal_inr"]) > 0)}
                for bt in sorted(m.benchmarks)] if m and since < m.from_date <= until else []  # a move from verified news, applied by the engine from today
        ch = all_changes[:limit]
        return {"since": since, "until": until, "total_changes": len(all_changes), "truncated": len(all_changes) > len(ch),
                "changes": [{"benchmark_type": c.benchmark_type, "lender_id": c.lender_id, "effective_date": c.effective_date, "old_pct": c.old_pct,
                             "new_pct": c.new_pct, "change_pct": c.change_pct, "loans_affected": len(c.affected_loans), "example_loans": c.affected_loans[:5]}
                            for c in ch] + news}

    def rate_story(self, loan_id: str) -> dict:
        """Where the loan's rate comes from, for the loan screen: the benchmark and the spread behind today's rate, and what the next reset brings.
        Every value is read from the engine's rate history; nothing is calculated here. A fixed loan has one rate and no resets."""
        row = self.loan_row(loan_id)
        if row["rate_type"] == "fixed":
            return {"loan_id": loan_id, "rate_type": "fixed", "rate_pct": row["fixed_rate_pct"]}
        terms = contract_from_row(row).terms
        reset = next_reset(terms, self.as_of, self.base_rates, self.as_of)
        on = lambda day: self.base_rates.benchmark_on(terms.benchmark_type, terms.lender_id, day)  # noqa: E731
        return {"loan_id": loan_id, "rate_type": "floating", "benchmark_type": terms.benchmark_type, "spread_pct": terms.spread_pct, "rate_pct": reset.current_rate_pct,
                "last_reset": reset.last_reset, "benchmark_at_last_reset": on(reset.last_reset), "benchmark_now": on(self.as_of),
                "next_reset": reset.next_reset, "next_rate_pct": reset.next_rate_pct, "next_change_pct": reset.change_pct}

    def reset_info(self, loan_id: str) -> dict:
        """Skill 16: the loan's last reset, its next reset, and the rate it will get (benchmarks held at today's value)."""
        return {"loan_id": loan_id, "reset": next_reset(contract_from_row(self.loan_row(loan_id)).terms, self.as_of, self.base_rates, self.as_of)}

    def life_events(self, borrower_id: str, since: date) -> dict:
        """Skill 17: income changes, bonuses and part-prepayments since a date."""
        self.borrower_row(borrower_id)
        return {"borrower_id": borrower_id, "events": new_events(borrower_id, since, self.as_of, self.t["life_events"])}

    def minimum_emi_for(self, loan_id: str) -> dict:
        """Skill 26: the smallest EMI that repays the loan within its maximum tenure at the rate for the next period."""
        pos = self.position(loan_id)
        needed, raised = minimum_emi(pos.balance, next_period_rate(pos, self.rates), pos.emis_paid, pos.loan_type, pos.emi)
        return {"loan_id": loan_id, "current_emi": pos.emi, "minimum_emi": needed, "must_raise": raised}

    def moratorium(self, loan_id: str) -> dict:
        """Skill 27: the interest that built up during the moratorium and was added to the loan."""
        return {"loan_id": loan_id, "moratorium_interest": moratorium_interest(contract_from_row(self.loan_row(loan_id)), self.rates)}

    def repricing(self, loan_id: str) -> dict:
        """Skill 35: move an MCLR loan to the same lender's repo-linked rate. The fee must have been given by the person (ADR 0001)."""
        row = self.loan_row(loan_id)
        conversion_fee = self.person_facts.get(("conversion_fee", loan_id))
        if conversion_fee is None:
            raise MissingInformation("the fee your lender charges to move this loan to repo-linked pricing",
                                     "It is not in the data. Please ask the person; never assume it, not even zero.")
        b = self.borrower_row(row["borrower_id"])
        band = self.profile(row["borrower_id"]).credit_score_band
        premium = self.premiums[(self.lender_type[row["lender_id"]], band)]
        return {"loan_id": loan_id, "repricing": same_lender_repricing(self.position(loan_id), self.rates, self.t["rate_table"], premium, conversion_fee)}

    def alert_worthwhile(self, monthly_saving_now: Decimal, saving_when_declined: Decimal | None = None) -> dict:
        """Skill 19 (code part): repeat a declined alert only if the saving has grown by more than 20%."""
        if monthly_saving_now <= 0:
            return {"raise_alert": False}  # no saving, no alert
        return {"raise_alert": should_alert(monthly_saving_now, saving_when_declined)}
