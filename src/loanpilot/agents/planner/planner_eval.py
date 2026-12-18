"""Does the Planner always name a priced option, and always the engine's own first choice? (role card: "Done when")

For every open loan the engine prices the options after a rate change, and (where the rules allow a prepayment, that is, outside a lock-in) after
prepaying a tenth of the balance; a prepayment bigger than the borrower's savings is marked not affordable by the engine. A scripted model then tries to recommend EACH option in turn. Exactly one must be accepted, and it must be the option an
independent oracle (lowest interest plus charges among the options the engine does not flag) picks. DC03, DC04, DC05, DC07 and DC08 are
listed separately. DC01, DC02 and DC06 (refinance) wait for the Refinance Monitor (4.4).
This checks the code around the model, not the live AI. Run: python -m loanpilot.agents.planner.planner_eval
(writes Agents/planner/reports/accuracy-report.md)
"""

import time
from decimal import Decimal
from pathlib import Path

from ...engine.affordability import FLAGGED
from ...service import LoanPilotService
from ...store import _plain
from ...tools import ToolError
from ...workflow.routing import PLANNER, Route
from .planner import PlannerRequest, PlannerSession

REPORT = Path(__file__).resolve().parents[4] / "Agents" / "planner" / "reports" / "accuracy-report.md"
DEMO = {"DC03": ("LN00003", "prepay"), "DC04": ("LN00004", "prepay"), "DC05": ("LN00005", "rate"), "DC08": ("LN00010", "prepay")}


def _session(svc, borrower_id, loan_id=None):
    route = Route("borrower_question")
    route.choose(PLANNER)
    return PlannerSession(PlannerRequest("borrower_question", borrower_id, loan_id), svc, None, route)  # type: ignore[arg-type]


def _options_of(svc, loan_id, kind):
    """(engine options as dicts, the oracle's first choice) or None when the engine prices nothing for this loan."""
    if kind == "rate":
        opts = list(svc.rate_change_options(loan_id)["options"])
    else:
        amount = (Decimal(svc.loan_row(loan_id)["outstanding_principal_inr"]) / 10).quantize(Decimal("1"))
        plan = svc.part_prepayment(loan_id, amount)["plan"]
        opts = [plan.no_prepayment, plan.reduce_tenure, plan.reduce_emi]
    ok = [o for o in opts if o.affordability not in FLAGGED]
    return opts, (min(ok, key=lambda o: (o.total_interest + o.extra_cost, o.emi)) if ok else None)


def check(svc, loan_id, kind) -> tuple[int, int, str | None]:
    """(options tried, options accepted, a problem) for one decision. (-1, 0, None) means the engine refuses to price it (a prepayment inside a lock-in)."""
    try:
        opts, oracle = _options_of(svc, loan_id, kind)
    except ValueError:
        return -1, 0, None
    s = _session(svc, svc.borrower_of(loan_id), loan_id)
    rows = [_plain(o) for o in opts]
    d = s.book.add_options(f"{kind} on {loan_id}", rows, loan_id)
    accepted = []
    for c in d.candidates:
        fresh = _session(svc, svc.borrower_of(loan_id), loan_id)
        fresh.book.decisions.append(d)
        try:
            fresh._record(d.id, c.id, ["It is the engine's first choice."])
            accepted.append(c.label)
        except ToolError:
            pass
    if oracle is None:
        return len(d.candidates), len(accepted), (f"{loan_id} {kind}: every option is flagged yet {accepted} was accepted" if accepted else None)
    if accepted != [oracle.name]:
        return len(d.candidates), len(accepted), f"{loan_id} {kind}: accepted {accepted}, the oracle picks {oracle.name!r}"
    return len(d.candidates), len(accepted), None


def run(loans: list[str] | None = None) -> dict:
    svc = LoanPilotService()
    open_loans = loans or [l for l, r in svc.loans.items() if Decimal(r["outstanding_principal_inr"]) > 0]
    t0 = time.time()
    decisions = tried = accepted = all_flagged = 0
    skipped = {"rate": 0, "prepay": 0}
    problems: list[str] = []
    for loan_id in open_loans:
        for kind in ("rate", "prepay"):
            n, a, problem = check(svc, loan_id, kind)
            if n < 0:
                skipped[kind] += 1
                continue
            decisions += 1 if n else 0
            all_flagged += 1 if n and not a and not problem else 0
            tried, accepted = tried + n, accepted + a
            if problem:
                problems.append(problem)
    # DC07: which loan first
    s = _session(svc, "B0007")
    result = _plain(svc.prepayment_priority("B0007", Decimal(300000)))
    d = s.book.add_prepayment_order("B0007", result, Decimal(300000))
    first = d.candidates[0]
    dc07 = (first.loan_id, svc.loan_row(first.loan_id)["loan_type"])
    demo = {}
    for dc, (loan_id, kind) in DEMO.items():
        opts, oracle = _options_of(svc, loan_id, kind)
        demo[dc] = oracle.name if oracle else "none (every option flagged)"
    demo["DC07"] = f"put the money into {dc07[0]} ({dc07[1]} loan)"
    return {"loans": len(open_loans), "decisions": decisions, "tried": tried, "accepted": accepted, "all_flagged": all_flagged, "skipped": skipped, "problems": problems, "demo": demo, "seconds": round(time.time() - t0)}


def write_report(r: dict) -> None:
    ok = not r["problems"] and r["accepted"] <= r["decisions"]
    lines = [
        "# Planner: accuracy report", "",
        "Measured with a scripted stand-in for the AI (the live AI is not connected yet), so this tests the code around the model: a recommendation must name a priced option, and must be the engine's own first choice.", "",
        f"- Open loans checked: **{r['loans']}**; decisions checked (rate-change options, and the options after prepaying a tenth of the balance where the rules allow it): **{r['decisions']}**",
        f"- Options a scripted model tried to recommend, one at a time: **{r['tried']}**; accepted: **{r['accepted']}** (one per decision at most: only the engine's first choice among the options it does not flag)",
        f"- Decisions where the engine flags every option, so nothing may be recommended and the Planner hands over to a person: **{r['all_flagged']}**",
        f"- Not checked, because the engine itself refuses to price them: rate-change **{r['skipped']['rate']}**, prepayment **{r['skipped']['prepay']}** loans (a prepayment inside its lock-in)",
        f"- Decisions where the accepted option was not the oracle's pick, or a flagged option was accepted: **{len(r['problems'])}**",
        "- Result: **" + ("the Planner can only recommend the engine's first choice, on every loan the engine prices" if ok else "PROBLEMS FOUND") + "**", "",
        "Scope, honestly: the oracle uses the plan's own definition of cost (interest plus charges, among options the engine does not flag), the same as the Planner, so this proves the wiring and the enforcement, not that the definition is the right one. The AI's reasons, the income and loan-order paths and the route are covered by the unit tests, not by this sweep.", "",
        "## The demo cases", "",
        "| Case | The engine's first choice (what the Planner may recommend) |", "|---|---|",
    ]
    lines += [f"| {dc} | {text} |" for dc, text in sorted(r["demo"].items())]
    lines += ["| DC01, DC02, DC06 | Refinance cases: they wait for the Refinance Monitor (plan item 4.4) |", ""]
    lines += [f"- {p}" for p in r["problems"][:20]]
    lines += ["", "Rebuild: `python -m loanpilot.agents.planner.planner_eval`.", ""]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    result = run()
    write_report(result)
    print({k: (v if not isinstance(v, (list, dict)) else len(v)) for k, v in result.items()})
