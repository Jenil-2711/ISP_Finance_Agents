"""Does every figure in the Explainer's text equal the engine's, and is every corrupted text refused? (role card: "Done when")

For every open loan the Planner's decisions (the rate-change options, and a prepayment where the rules allow one) with the loan's real rule notes,
and the Monitor's verdict, are built straight from the engine with no agent in between; for every borrower, the loan order and an income drop.
A scripted model writes the explanation with slots, and each figure shown is parsed back to a number and compared with the engine's own value
(so the check does not rely on the code that formats money). Then corrupted versions of the text must each be refused FOR THE RIGHT REASON.
This checks the code around the model (slots, filling, the check), not the live AI. Run: python -m loanpilot.agents.explainer.explainer_eval
(writes Agents/explainer/reports/accuracy-report.md)
"""

import re
import tempfile
import time
from datetime import date
from decimal import Decimal
from pathlib import Path

from ...agent import Budget, HandOverNeeded, RunLog
from ...guards import MONTHS
from ...llm import FakeClient, LLMResponse, Usage
from ...service import LoanPilotService
from ...store import KnownPersonalData, _plain
from ...workflow.routing import PLANNER, Route
from ..planner.planner import PlannerOutcome, PlannerRequest, PlannerSession, Recommendation
from ..planner.ranking import LOWEST_COST, close_with, engine_order
from ..refinance_monitor.monitor import MonitorOutcome
from ..refinance_monitor.verdict import Evidence, derive
from .explainer import parse, start_explainer
from .slots import build_catalog

REPORT = Path(__file__).resolve().parents[4] / "Agents" / "explainer" / "reports" / "accuracy-report.md"
# "My proposal: <label>." reads right for every label the engine uses ("no prepayment", "EMI +20%", "put the money into LN00009"),
# where "My proposal is to <label>" did not.
TEMPLATES = {
    "options": "My proposal: {T.rec.label}. Your EMI would be {T.rec.emi} and your loan would end on {T.rec.end_date}, {T.rec.months} from now, with {T.rec.total_interest} in interest and {T.rec.charges} in charges.@BASE@",
    "prepayment_order": "My proposal: {T.rec.label} first. It returns {T.rec.return_pct} a year after a {T.rec.charge} charge and saves {T.rec.interest_saved} in interest.",
    "income_drop": "My proposal: {T.rec.label}. Your EMIs would be {T.rec.total_emi}, which is {T.rec.emi_share_pct} of your income, leaving {T.rec.spare_money} a month.",
}
BASE = " Against {T.base.total_interest} if you change nothing."


def _say(text):
    return LLMResponse(text=text, usage=Usage(1, 1))


def _longdate_to_iso(text: str) -> str:
    d, m, y = text.split()
    return date(int(y), MONTHS.index(m.lower()) + 1, int(d)).isoformat()


def _number(display: str) -> Decimal:
    return Decimal(display.replace("₹", "").replace(",", "").replace("%", "").replace("months", "").replace("month", "").strip())


def recommendation(d):
    order = engine_order(d, LOWEST_COST)
    if not order:
        return None  # every option flagged: the Planner would hand over, so there is nothing to explain
    return Recommendation(d, order[0], order, close_with(d, LOWEST_COST), ("It is the engine's first choice.",), ())


def loan_planner_outcome(svc: LoanPilotService, loan_id: str):
    """The rate-change decision and, where the rules allow, a prepayment decision, with the loan's real rule notes (built as the Planner builds them)."""
    borrower = svc.borrower_of(loan_id)
    route = Route("borrower_question")
    route.choose(PLANNER)
    session = PlannerSession(PlannerRequest("borrower_question", borrower, loan_id), svc, None, route)  # type: ignore[arg-type]
    session.book.add_options(f"Options after the rate change on {loan_id}", [_plain(o) for o in svc.rate_change_options(loan_id)["options"]], loan_id)
    try:
        amount = (Decimal(svc.loan_row(loan_id)["outstanding_principal_inr"]) / 10).quantize(Decimal("1"))
        plan = svc.part_prepayment(loan_id, amount)["plan"]
        session.book.add_options(f"What to do with ₹{amount} on {loan_id}", [_plain(x) for x in (plan.no_prepayment, plan.reduce_tenure, plan.reduce_emi)], loan_id)
    except ValueError:
        pass  # a prepayment inside a lock-in: the engine refuses to price it
    recs = tuple(r for r in (recommendation(d) for d in session.book.decisions) if r is not None)
    if not recs:
        return None
    return PlannerOutcome("ready", recs, rule_notes=session._rule_notes(), assumptions=("Benchmarks stay at today's value after today.",), goal_note="You did not tell me a goal, so I used the lowest total cost.")


def borrower_planner_outcome(svc: LoanPilotService, borrower_id: str):
    """The loan order and an income drop of a fifth, for one borrower."""
    route = Route("borrower_question")
    route.choose(PLANNER)
    session = PlannerSession(PlannerRequest("borrower_question", borrower_id), svc, None, route)  # type: ignore[arg-type]
    if svc.positions_of(borrower_id):
        amount = max(Decimal(1), (Decimal(svc.borrower_row(borrower_id)["liquid_savings_inr"]) / 10).quantize(Decimal("1")))
        session.book.add_prepayment_order(borrower_id, _plain(svc.prepayment_priority(borrower_id, amount)), amount)
        income = Decimal(svc.borrower_row(borrower_id)["monthly_net_income_inr"]) * Decimal("0.8")
        session.book.add_income_change(borrower_id, _plain(svc.income_change(borrower_id, income.quantize(Decimal("0.01")))))
    recs = tuple(r for r in (recommendation(d) for d in session.book.decisions) if r is not None)
    return PlannerOutcome("ready", recs, assumptions=("Benchmarks stay at today's value after today.",)) if recs else None


def monitor_outcome(svc: LoanPilotService, loan_id: str) -> MonitorOutcome:
    scan = _plain(svc.better_offers(loan_id))
    rules = _plain(svc.rules_for_loan(loan_id))
    mclr = svc.loan_row(loan_id)["benchmark_type"] == "mclr"
    v = derive(loan_id, Evidence(scan, rules, svc.as_of, None, mclr, None))
    return MonitorOutcome("needs_information" if v.incomplete else "ready", verdicts=(v,), needs=v.needs)


def write_text(po, mo, catalog) -> str:
    paragraphs = []
    for n, rec in enumerate(po.recommendations, 1) if po else ():
        tpl = TEMPLATES[rec.decision.kind].replace("@BASE@", BASE if f"d{n}.base.total_interest" in catalog.slots else "")
        paragraphs.append(f"[d{n}] " + tpl.replace("T.", f"d{n}."))
    if mo:
        offer = " Offer {v1.offer} would cost {v1.switching_cost} to switch to, and saves {v1.net_saving} after that." if "v1.offer" in catalog.slots else ""
        paragraphs.append("[v1] The answer is {v1.verdict}. {v1.reason1}" + offer)
    return "\n".join(paragraphs)


def expected_values(po, svc) -> dict[str, Decimal | str]:
    """What the engine says for the figures of the recommended options, taken from the Planner's own candidate figures, not from the slots."""
    want: dict[str, Decimal | str] = {}
    for n, rec in enumerate(po.recommendations, 1) if po else ():
        g = rec.option.figures
        p = f"d{n}.rec."
        if rec.decision.kind == "options":
            want |= {p + "emi": Decimal(g["emi"]), p + "months": Decimal(g["months"]), p + "end_date": g["end_date"], p + "total_interest": Decimal(g["total_interest"]),
                     p + "charges": Decimal(g.get("extra_cost", "0")), p + "total_cost": Decimal(g["total_interest"]) + Decimal(g.get("extra_cost", "0"))}
        elif rec.decision.kind == "prepayment_order":
            want |= {p + "return_pct": Decimal(g["return_pct"]), p + "charge": Decimal(g["charge"]), p + "interest_saved": Decimal(g["interest_saved"])}
        else:
            want |= {p + "total_emi": Decimal(g["total_emi"]), p + "emi_share_pct": Decimal(g["emi_share_pct"]), p + "spare_money": Decimal(g["spare_money"])}
    return want


CORRUPTIONS = {  # what is added or changed, and the reason that must appear in the refusal
    "a digit": (lambda t: t + " It saves 5000.", "written by you"), "a number word": (lambda t: t + " It saves forty thousand.", "written by you"),
    "a percent sign": (lambda t: t + " That is 8%.", "written by you"), "a slot that does not exist": (lambda t: t + " {d1.rec.nonsense}", "is not a slot"),
    "no answer": (lambda t: re.sub(r"\{(d1\.rec\.label|v1\.verdict)\}", "this", t), "must state the answer"), "a forbidden phrase": (lambda t: t + " This is guaranteed.", "not allowed"),
    "markup": (lambda t: t + " <b>now</b>", "markup"), "no tag": (lambda t: re.sub(r"\[[dv]\d\] ", "", t, count=1), ("start each paragraph", "text before the first tag")),
    "a web address": (lambda t: t + " See https://x.example", "web address"), "glued slots": (lambda t: t.replace(" {d1.rec.emi}", " {d1.rec.emi}{d1.rec.emi}", 1), "nothing between them"),
}


def run(loans: list[str] | None = None, adversarial_every: int = 8) -> dict:
    svc = LoanPilotService()
    open_loans = loans or [l for l, r in svc.loans.items() if Decimal(r["outstanding_principal_inr"]) > 0]
    borrowers = sorted({svc.borrower_of(l) for l in open_loans})
    t0 = time.time()
    explained = figures = adv_tried = decisions = with_notes = 0
    problems: list[str] = []
    skipped = 0
    cases = [(l, loan_planner_outcome(svc, l), monitor_outcome(svc, l)) for l in open_loans] + [(b, borrower_planner_outcome(svc, b), None) for b in borrowers]
    with tempfile.TemporaryDirectory() as d:
        log = RunLog(Path(d) / "log.jsonl", KnownPersonalData())
        for i, (key, po, mo) in enumerate(cases):
            if po is None and mo is None:
                skipped += 1
                continue
            cat = build_catalog(po, mo)
            text = write_text(po, mo, cat)
            try:
                out = start_explainer(FakeClient([_say(text)]), po, mo, log, Budget(Decimal(100), Decimal(10**6)), model="scripted").run(str(key))
            except HandOverNeeded as exc:
                problems.append(f"{key}: {exc.reason}")
                continue
            explained += 1
            decisions += len(out.paragraphs)
            with_notes += 1 if po and po.rule_notes else 0
            want = expected_values(po, svc)
            for f in out.figures:
                figures += 1
                if f.slot in want:
                    got = f.display
                    ok = (_longdate_to_iso(got) == want[f.slot]) if f.slot.endswith("end_date") else (_number(got) == want[f.slot])
                    if not ok:
                        problems.append(f"{key}: {f.slot} shows {f.display}, the engine says {want[f.slot]}")
            if not out.number_check_passed:
                problems.append(f"{key}: the number check did not pass")
            if i % adversarial_every == 0:
                for what, (corrupt, needle) in CORRUPTIONS.items():
                    bad = corrupt(text)
                    if bad == text:
                        continue
                    adv_tried += 1
                    reasons = parse(bad, cat)[1]
                    needles = needle if isinstance(needle, tuple) else (needle,)
                    if not any(n in r for r in reasons for n in needles):
                        problems.append(f"{key}: a text with {what} was not refused for the right reason ({reasons[:2]})")
    return {"loans": len(open_loans), "borrowers": len(borrowers), "explained": explained, "decisions": decisions, "figures": figures, "adversarial": adv_tried, "skipped": skipped,
            "with_rule_notes": with_notes, "problems": problems, "seconds": round(time.time() - t0)}


def write_report(r: dict) -> None:
    ok = not r["problems"]
    lines = [
        "# Explainer: accuracy report", "",
        "Measured with a scripted stand-in for the AI (the live AI is not connected yet), so this tests the code around the model: the slots, the filling, the check and the refusals.", "",
        f"- Cases: **{r['loans']}** open loans (every loan with a balance in dataset v1), each with the Planner's rate-change decision and a prepayment decision where the rules allow one, the loan's real rule notes, and the Monitor's verdict; and **{r['borrowers']}** borrowers, each with the loan order and an income drop of a fifth",
        f"- Explanations written and accepted: **{r['explained']}** (**{r['decisions']}** paragraphs, **{r['figures']}** figures shown); loans whose explanation carries the Planner's rule-breach notes: **{r['with_rule_notes']}**",
        "- Each figure of a recommended option was parsed back to a number (or date) and compared with the engine's own value for it",
        f"- Cases with nothing to explain (the engine flags every option, so the Planner would hand over): **{r['skipped']}**",
        f"- Corrupted texts tried (a digit, a number word, a percent sign, a made-up slot, no answer, a forbidden phrase, markup, no tag, a web address, glued slots): **{r['adversarial']}**; each had to be refused **for the reason that corruption causes**",
        f"- Problems: **{len(r['problems'])}**",
        "- Result: **" + ("every figure equals the engine's, and every corrupted text was refused for the right reason" if ok else "PROBLEMS FOUND") + "**", "",
        "Scope, honestly: the scripted text is written with slots by design, so this proves that the code fills the right engine value into every slot, that the fixed sentences (including the rule-breach notes) do not trip the check, and that every corrupted text it was shown is refused. "
        "It cannot show that a live AI will choose the right slot for a sentence or that its wording is true: no code can fully check that the AI's words are true (calling a worse option the better one, a swapped old and new EMI, a wrong direction word such as 'higher' or 'sooner'). "
        "The slot values are shown to the AI, an option's figures must sit in a sentence that names it, and the Planner's and Monitor's own reasons are given as context; the rest is for the live-AI measurements (plan item 4.6).", "",
    ] + [f"- {p}" for p in r["problems"][:20]] + ["", "Rebuild: `python -m loanpilot.agents.explainer.explainer_eval`.", ""]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    result = run()
    write_report(result)
    print({k: (v if not isinstance(v, list) else len(v)) for k, v in result.items()})
