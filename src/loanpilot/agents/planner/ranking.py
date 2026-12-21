"""The Planner's decisions and the engine's own ranking of them: pure code, no AI.

A *decision* is a set of choices the person can really make (the options after a rate change, after a prepayment, after an income
change, or which loan to pay down first). The standard "benchmark +0.50 points" rows are stress tests, not choices, so they are
never a decision. For each decision this module works out which options are eligible and in what order the engine ranks them
under the person's goal (skill 14). The AI never ranks; it may only recommend the engine's first choice.
"""

from dataclasses import dataclass, field
from decimal import Decimal

from ...engine.affordability import FLAGGED
from ...engine.replan import Option
from ...money import inr

LOWEST_COST, LOWEST_EMI, FINISH_SOONER = "lowest total cost", "lowest EMI", "finish sooner"
GOALS = (LOWEST_COST, LOWEST_EMI, FINISH_SOONER)
DEFAULT_GOAL = LOWEST_COST  # skill 14: with no goal stated, choose lowest total cost and say so
CLOSE_RS = Decimal(1000)  # skill 14: two options within Rs 1,000 on total cost are shown as equal
CHOICE_TOOLS = ("replan_rate_change", "replan_part_prepayment", "replan_income_change")  # tools whose options are choices


@dataclass(frozen=True)
class Candidate:
    id: str
    label: str
    figures: dict  # the engine's own figures for this option, as strings
    affordability: str | None = None
    note: str = ""
    loan_id: str | None = None

    @property
    def flagged(self) -> str | None:
        """Why the engine flags this option, or None. A flagged option is never recommended."""
        return f"the engine marks it {self.affordability}" + (f" ({self.note.rstrip('.')})" if self.note else "") if self.affordability in FLAGGED else None


def rupees(value) -> str:
    """₹ with Indian digit grouping for a title (formatting only; an amount that is not in whole paise is shown as it came)."""
    try:
        return inr(value)
    except ValueError:
        return f"₹{value}"


@dataclass(frozen=True)
class Decision:
    id: str
    title: str
    kind: str  # options, prepayment_order or income_drop
    candidates: tuple[Candidate, ...]
    excluded: tuple[tuple[str, str], ...] = ()  # (what, why) left out of the choice by the engine
    given_order: tuple[str, ...] = ()  # for prepayment_order and income_drop: the engine's own order of candidate ids
    loan_id: str | None = None

    @property
    def eligible(self) -> tuple[Candidate, ...]:
        return tuple(c for c in self.candidates if c.flagged is None)

    @property
    def blocked(self) -> tuple[tuple[str, str], ...]:
        return tuple((c.label, c.flagged) for c in self.candidates if c.flagged) + tuple(self.excluded)


def total_cost(c: Candidate) -> Decimal:
    """Interest over the rest of the loan plus charges paid now: the engine's own definition (`Option.total`)."""
    f = c.figures
    return Option(c.label, Decimal(f["emi"]), int(f["months"]), f["end_date"], Decimal(f["total_interest"]), Decimal(f.get("extra_cost", "0"))).total


def engine_order(d: Decision, goal: str) -> tuple[str, ...]:
    """Candidate ids, the engine's first choice first, over the eligible options only."""
    if goal not in GOALS:
        raise ValueError(f"the goal must be one of {GOALS}")
    ok = {c.id: c for c in d.eligible}
    if d.kind in ("prepayment_order", "income_drop"):
        order = [i for i in d.given_order if i in ok]
        if d.kind == "income_drop" and goal == LOWEST_EMI:  # stretching is what lowers the EMI
            order.sort(key=lambda i: 0 if ok[i].figures.get("stretches") else 1)
        return tuple(order)
    key = {LOWEST_COST: lambda c: (total_cost(c), Decimal(c.figures["emi"]), c.id),
           LOWEST_EMI: lambda c: (Decimal(c.figures["emi"]), total_cost(c), c.id),
           FINISH_SOONER: lambda c: (int(c.figures["months"]), total_cost(c), c.id)}[goal]
    return tuple(c.id for c in sorted(ok.values(), key=key))


def close_with(d: Decision, goal: str) -> tuple[str, ...]:
    """Options within Rs 1,000 of the first choice on total cost (skill 14: show them as equal)."""
    if goal != LOWEST_COST or d.kind != "options":
        return ()
    order = engine_order(d, goal)
    if len(order) < 2:
        return ()
    by = {c.id: c for c in d.eligible}
    top = total_cost(by[order[0]])
    return tuple(i for i in order[1:] if total_cost(by[i]) - top <= CLOSE_RS)


# ---------------------------------------------------------------- decisions from what the engine returned
def _figs(o: dict) -> dict:
    f = {"emi": o["emi"], "months": str(o["months"]), "end_date": o["end_date"], "total_interest": o["total_interest"], "extra_cost": o.get("extra_cost", "0")}
    f["total_cost"] = str(Option(o.get("name", ""), Decimal(f["emi"]), int(f["months"]), f["end_date"], Decimal(f["total_interest"]), Decimal(f["extra_cost"])).total)
    return f


@dataclass
class DecisionBook:
    """The decisions of one run, numbered d1, d2, ... in the order they were found."""

    decisions: list[Decision] = field(default_factory=list)

    def _id(self) -> str:
        return f"d{len(self.decisions) + 1}"

    def add_options(self, title: str, rows: list[dict], loan_id: str | None) -> Decision | None:
        """A decision from a list of the engine's options (dicts with name, emi, months, end_date, total_interest...)."""
        if not rows:
            return None
        did = self._id()
        cands = tuple(Candidate(f"{did}.{n}", r["name"], _figs(r), r.get("affordability"), r.get("note", ""), loan_id) for n, r in enumerate(rows, 1))
        d = Decision(did, title, "options", cands, loan_id=loan_id)
        self.decisions.append(d)
        return d

    def add_prepayment_order(self, borrower_id: str, result: dict, amount: Decimal) -> Decision | None:
        """Which loan to pay down first, from `prioritise_prepayment`: the engine's order is the ranking.
        If the amount is more than the borrower's liquid savings, every choice is marked not affordable: the money is not there."""
        ranked = result.get("ranked", [])
        skipped = tuple((l, why) for l, why in result.get("skipped", []))
        if not ranked:
            return None
        did = self._id()
        short = not result.get("within_savings", True)
        note = f"the amount is more than the liquid savings of ₹{result['liquid_savings']}" if short else ""
        cands = tuple(Candidate(f"{did}.{n}", f"put the money into {r['loan_id']}", {k: v for k, v in r.items() if k != "loan_id"},
                                "not affordable" if short else None, note, r["loan_id"]) for n, r in enumerate(ranked, 1))
        d = Decision(did, f"Which loan to pay down first, for {borrower_id}, with {rupees(amount)}", "prepayment_order", cands, skipped, tuple(c.id for c in cands))
        self.decisions.append(d)
        return d

    def add_income_change(self, borrower_id: str, result: dict) -> list[Decision]:
        """An income change. A rise: one decision per loan. A drop: keep every EMI, or stretch every loan (the engine's own affordability picks)."""
        out: list[Decision] = []
        if result["direction"] == "rise":
            for loan_id, rows in sorted(result["options"].items()):
                d = self.add_options(f"EMI options for {loan_id} after the rise in income", rows, loan_id)
                if d:
                    out.append(d)
            return out
        plan = result["plan"]
        did = self._id()
        keep = {"loans": [{"loan_id": l, **_figs(k)} for l, k, _ in plan["stretch_options"]], "stretches": False, "affordability": plan["after"]["status"],
                "emi_share_pct": plan["after"]["emi_share_pct"], "spare_money": plan["after"]["spare_money"], "total_emi": plan["after"]["total_emi"]}
        stretch = {"loans": [{"loan_id": l, **_figs(s)} for l, _, s in plan["stretch_options"]], "stretches": True, "affordability": plan["after_stretching_all"]["status"],
                   "emi_share_pct": plan["after_stretching_all"]["emi_share_pct"], "spare_money": plan["after_stretching_all"]["spare_money"],
                   "total_emi": plan["after_stretching_all"]["total_emi"]}
        cands = (Candidate(f"{did}.1", "keep every EMI as it is", keep, keep["affordability"]),
                 Candidate(f"{did}.2", "stretch every loan to its longest allowed tenure", stretch, stretch["affordability"]))
        d = Decision(did, f"Income fell: keep or stretch, for {borrower_id}", "income_drop", cands, given_order=(cands[0].id, cands[1].id))
        self.decisions.append(d)
        return [d]

    def get(self, decision_id: str) -> Decision:
        for d in self.decisions:
            if d.id == decision_id:
                return d
        raise KeyError(decision_id)
