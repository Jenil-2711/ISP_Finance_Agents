"""The Explainer's slots: the only way a figure can get into its text (grilling E1).

Code turns the Planner's and the Monitor's results into a catalogue of named slots, each holding one of the engine's exact values, the way
it is shown to the person, and where it came from. The AI writes sentences containing `{slot}` tokens; code fills them. The AI may SEE the
values (E5) so it can say whether a payment is higher or a loan ends sooner, but it can only write a figure by naming its slot.
Nothing here calculates: every value is copied from an engine result, and money is only formatted (Indian digit grouping).
"""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from ...engine.refinance import saving_after_cost
from ...guards import MONTHS, find_numbers
from ...money import inr  # noqa: F401  (shown by the package)

MONEY, PERCENT, COUNT, DATE, TEXT = "money", "percent", "count", "date", "text"


def longdate(iso: str) -> str:
    """2036-11-05 as 5 November 2036 (the voice of docs/Design/agent-responses.md). Formatting only."""
    d = date.fromisoformat(iso)
    return f"{d.day} {MONTHS[d.month - 1].capitalize()} {d.year}"


def months(n) -> str:
    n = int(n)
    return f"{n} month" + ("" if n == 1 else "s")


@dataclass(frozen=True)
class Slot:
    name: str
    display: str  # what the person reads
    kind: str  # money, percent, count, date or text (an engine text such as an option's name)
    source: str  # where it came from, for the source list
    meaning: str = ""  # what it is, for the AI
    requires: str = ""  # a slot the same paragraph must also use, so that the person sees which option or offer this figure belongs to


@dataclass
class SlotCatalog:
    slots: dict[str, Slot] = field(default_factory=dict)
    answers: dict[str, str] = field(default_factory=dict)  # paragraph tag -> the slot its text must use (the answer)
    titles: dict[str, str] = field(default_factory=dict)  # paragraph tag -> what the paragraph is about

    def add(self, name: str, display: str, kind: str, source: str, meaning: str = "", requires: str = "") -> None:
        self.slots[name] = Slot(name, str(display), kind, source, meaning, requires)

    def tags(self) -> list[str]:
        return list(self.answers)

    def owned_by(self, tag: str) -> dict[str, Slot]:
        return {n: s for n, s in self.slots.items() if n.startswith(tag + ".")}

    def allowed_numbers(self, extra_money=()):
        """Every number an explanation may contain, by kind: the slots' own values, and the numbers inside the engine's own texts."""
        money: set[Decimal] = set(extra_money)
        percent: set[Decimal] = set()
        counts: set[int] = set()
        dates: set[date] = set()

        def take(display: str, kind: str):
            found = find_numbers(display)
            for f in found:
                if f.value is None:
                    continue
                if f.kind == "money":
                    money.add(Decimal(f.value))
                elif f.kind == "percent":
                    percent.add(Decimal(f.value))
                elif f.kind == "count":
                    counts.add(int(f.value))
                elif f.kind == "date":
                    dates.add(f.value)
                else:  # a number with no unit (such as "month 15"): it may be money or a count
                    money.add(Decimal(f.value))
                    if Decimal(f.value) == Decimal(f.value).to_integral_value():
                        counts.add(int(f.value))

        for s in self.slots.values():
            take(s.display, s.kind)
        return money, percent, counts, dates


# ---------------------------------------------------------------- building the catalogue from the Planner's and the Monitor's results
BASELINES = ("keep the EMI, change the tenure", "no prepayment", "current EMI", "keep every EMI as it is")  # the engine's "change nothing" options


def _option_slots(cat: SlotCatalog, prefix: str, cand, source: str, kind: str) -> None:
    cat.add(f"{prefix}.label", cand.label, TEXT, source, "the option's name")
    # a figure of an option other than the recommended one or the baseline must come with that option's name in the same paragraph
    need = f"{prefix}.label" if ".alt" in prefix else ""
    add = lambda name, display, k, meaning: cat.add(f"{prefix}.{name}", display, k, source, meaning, need)  # noqa: E731
    if kind == "prepayment_order":
        g = cand.figures
        add("loan", cand.loan_id, TEXT, "the loan")
        add("prepaid", inr(g["prepaid"]), MONEY, "the amount that reaches the loan")
        add("charge", inr(g["charge"]), MONEY, "the prepayment charge, with GST")
        add("interest_saved", inr(g["interest_saved"]), MONEY, "interest saved over the rest of the loan")
        add("return_pct", f"{g['return_pct']}%", PERCENT, "the yearly return of paying this loan down, after its charge")
    elif kind == "income_drop":
        g = cand.figures
        add("affordability", cand.affordability or "not judged", TEXT, "the engine's affordability status")
        add("total_emi", inr(g["total_emi"]), MONEY, "all the EMIs together")
        add("spare_money", inr(g["spare_money"]), MONEY, "the money left each month after expenses and EMIs")
        add("emi_share_pct", f"{g['emi_share_pct']}%", PERCENT, "the EMIs as a share of income")
    else:
        g = cand.figures
        add("emi", inr(g["emi"]), MONEY, "the monthly EMI")
        add("months", months(g["months"]), COUNT, "months still to pay")
        add("end_date", longdate(g["end_date"]), DATE, "the date of the last EMI")
        add("total_interest", inr(g["total_interest"]), MONEY, "interest over the rest of the loan")
        add("charges", inr(g.get("extra_cost", "0")), MONEY, "charges paid now")
        add("total_cost", inr(g["total_cost"]), MONEY, "interest plus charges")
        add("affordability", cand.affordability or "not judged", TEXT, "the engine's affordability status")


def build_catalog(planner=None, monitor=None) -> SlotCatalog:
    """The slots for a case: `d1`, `d2`... for the Planner's decisions, `v1`, `v2`... for the Monitor's verdicts."""
    cat = SlotCatalog()
    if planner is not None:
        for n, rec in enumerate(planner.recommendations, 1):
            d, tag = rec.decision, f"d{n}"
            src = f"the Planner's decision on {d.loan_id or 'the loans'}"
            cat.titles[tag] = d.title
            cat.answers[tag] = f"{tag}.rec.label"
            cat.add(f"{tag}.title", d.title, TEXT, src, "what the decision is about")
            _option_slots(cat, f"{tag}.rec", rec.option, src, d.kind)
            base = next((c for c in d.candidates if c.label in BASELINES and c.id != rec.recommended), None)
            if base is not None:  # the plan if nothing changes: an unambiguous source for "if you change nothing"
                _option_slots(cat, f"{tag}.base", base, src, d.kind)
            others = [c for c in d.candidates if c.id != rec.recommended and c.flagged is None and (base is None or c.id != base.id)]
            order = {i: k for k, i in enumerate(rec.engine_order)}
            for k, c in enumerate(sorted(others, key=lambda c: order.get(c.id, 99))[:2], 1):
                _option_slots(cat, f"{tag}.alt{k}", c, src, d.kind)
            for k, (what, why) in enumerate(d.blocked[:2], 1):
                cat.add(f"{tag}.left{k}.label", what, TEXT, src, "an option left out")
                cat.add(f"{tag}.left{k}.why", why, TEXT, src, "why the engine left it out")
            if rec.close_with:
                close = next(c for c in d.candidates if c.id == rec.close_with[0])
                cat.add(f"{tag}.close.label", close.label, TEXT, src, "an option within ₹1,000 of the recommended one on total cost")
    if monitor is not None:
        for m, v in enumerate(monitor.verdicts, 1):
            tag = f"v{m}"
            src = f"the Refinance Monitor, loan {v.loan_id}"
            cat.titles[tag] = f"Should you switch {v.loan_id}?"
            cat.answers[tag] = f"{tag}.verdict"
            cat.add(f"{tag}.verdict", v.verdict + (" (incomplete)" if v.incomplete else ""), TEXT, src, "the engine's answer")
            cat.add(f"{tag}.loan", v.loan_id, TEXT, src, "the loan")
            for k, r in enumerate(v.reasons, 1):
                cat.add(f"{tag}.reason{k}", r, TEXT, src, "the engine's own reason")
            if v.lock_in_end:
                cat.add(f"{tag}.lock_in_end", longdate(v.lock_in_end), DATE, src, "the date the lock-in ends")
            if v.teaser_note:
                cat.add(f"{tag}.teaser_note", v.teaser_note, TEXT, src, "the engine's note on a teaser offer")
            b = v.best_offer
            if b:
                be, mg = b["break_even"], b["margin"]
                cat.add(f"{tag}.offer", b["offer_id"], TEXT, src, "the best offer that passes the checks")
                cat.add(f"{tag}.new_rate", f"{b['rate_pct']}%", PERCENT, src, "the offer's rate", f"{tag}.offer")
                cat.add(f"{tag}.old_emi", inr(be["old_emi"]), MONEY, src, "the EMI now")
                cat.add(f"{tag}.new_emi", inr(be["new_emi"]), MONEY, src, "the EMI after switching", f"{tag}.offer")
                cat.add(f"{tag}.first_month_saving", inr(be["first_month_saving"]), MONEY, src, "the saving in the first month only, not a total", f"{tag}.offer")
                cat.add(f"{tag}.switching_cost", inr(be["switching_cost"]), MONEY, src, "what switching costs, with GST", f"{tag}.offer")
                cat.add(f"{tag}.total_saving", inr(be["total_saving"]), MONEY, src, "the saving over the rest of the loan BEFORE the switching cost is taken off", f"{tag}.offer")
                cat.add(f"{tag}.net_saving", inr(saving_after_cost(Decimal(be["total_saving"]), Decimal(be["switching_cost"]))), MONEY, src,
                        "the saving over the rest of the loan AFTER the switching cost is taken off", f"{tag}.offer")
                cat.add(f"{tag}.break_even_month", f"month {be['break_even_month']}", COUNT, src, "the month the saving has paid back the cost", f"{tag}.offer")
                cat.add(f"{tag}.margin_months", months(mg["margin_months"]), COUNT, src, "months of the loan that remain after the break-even month", f"{tag}.offer")
    return cat
