"""Plan item 7.9: the Refinance Monitor run over every borrower, through the whole app (plan L7: "no crash, no unexplained alert, runtime recorded").

For every open loan of every borrower in dataset v1, one "Should I switch lenders?" case (a new offer, as the event simulator's button starts it)
goes through the real orchestrator, the Refinance Monitor, the Explainer, the number check and the SQLite store, on the labelled demo model
(`backend/demo_model.py`): no AI is called and nothing is paid. Each case must end in one of two ways:

  * waiting for the person's approval, with every number verified and a verdict that carries the engine's evidence
    (a Switch must name its offer, its break-even month and a passed margin check), or
  * handed over to the person, with the reason and what is needed.

Anything else (an exception, an "unexpected problem" hand-over, another end state, a Switch without its evidence) is a problem.

Scope, honestly: the demo model records the same verdict the independent check gives (`monitor_eval.oracle`), so this run does not test
the AI's judgement; it tests that the app's whole path holds on every loan. The verdicts themselves are checked by `monitor_eval`.
Run: python -m loanpilot.agents.refinance_monitor.batch_run   (writes Agents/refinance-monitor/reports/batch-run.md)
"""

import collections
import tempfile
import time
from decimal import Decimal
from pathlib import Path

from ...agent import RunLog
from ...backend.demo_model import DemoModel
from ...service import LoanPilotService
from ...store import KnownPersonalData
from ...workflow.orchestrator import Event, Orchestrator
from ...workflow.sqlite_store import SqliteStore
from .verdict import SWITCH, VERDICTS

REPORT = Path(__file__).resolve().parents[4] / "Agents" / "refinance-monitor" / "reports" / "batch-run.md"
WAITING, HANDED = "waiting_for_approval", "handed_over"
UNEXPECTED = "an unexpected problem"
# The demo model counts one token in and one out per call, so cost here means nothing; the caps are set so they never stop the batch.
CAP_PER_RUN, CAP_PER_DAY = Decimal(1000), Decimal(10) ** 9


def check_case(case, extra: dict) -> list[str]:
    """What is wrong with one finished case (empty: nothing)."""
    where = f"{case.loan_id} ({case.case_id})"
    if case.state == HANDED:
        h = extra.get("handover") or {}
        if UNEXPECTED in (h.get("reason") or ""):
            return [f"{where}: {h['reason']}"]
        if not (h.get("reason") or "").strip() or not (h.get("needed") or "").strip():
            return [f"{where}: handed over without a reason or without saying what is needed"]
        return []
    if case.state != WAITING:
        return [f"{where}: ended as '{case.state}', not waiting for approval or handed over"]
    problems = []
    p = case.proposal
    if p is None or not p.numbers_verified or not p.explanation.strip():
        problems.append(f"{where}: waiting for approval without a verified, written proposal")
    m = extra.get("monitor") or {}
    mine = [v for v in m.get("verdicts") or [] if v.get("loan_id") == case.loan_id]
    if len(mine) != 1:
        return problems + [f"{where}: {len(mine)} verdicts for the loan, not one"]
    v = mine[0]
    if v.get("verdict") not in VERDICTS or not v.get("reasons") or not (v.get("estimate") or "").strip():
        problems.append(f"{where}: a verdict without its reasons or its estimate note")
    if v.get("verdict") == SWITCH:
        o = v.get("best_offer") or {}
        if not o.get("offer_id") or not (o.get("break_even") or {}).get("break_even_month") or not (o.get("margin") or {}).get("passed"):
            problems.append(f"{where}: unexplained Switch: no offer, break-even month or passed margin check from the engine")
    if m.get("alert") and v.get("verdict") != SWITCH:
        problems.append(f"{where}: an alert was raised without a Switch verdict")
    return problems


def run(loans: list[str] | None = None) -> dict:
    svc = LoanPilotService()
    open_loans = loans or [l for l, r in svc.loans.items() if Decimal(r["outstanding_principal_inr"]) > 0]
    borrowers_with_loans = {svc.borrower_of(l) for l in open_loans}
    states, verdicts, handed_for = collections.Counter(), collections.Counter(), collections.Counter()
    problems, times = [], []
    t0 = time.time()
    with tempfile.TemporaryDirectory() as d:
        store = SqliteStore(Path(d) / "loanpilot.db")
        orch = Orchestrator(svc, store, lambda: DemoModel(svc), RunLog(Path(d) / "run.jsonl", KnownPersonalData()),
                            cap_per_run=CAP_PER_RUN, cap_per_day=CAP_PER_DAY)
        for loan_id in open_loans:
            start = time.perf_counter()
            try:
                case = orch.submit(Event("new_offer", svc.borrower_of(loan_id), loan_id, {}))
            except Exception as exc:  # the orchestrator promises never to raise: a raise is a crash
                problems.append(f"{loan_id}: crashed: {type(exc).__name__}: {exc}")
                states["crashed"] += 1
                continue
            finally:
                times.append(time.perf_counter() - start)
            extra = store.extra(case.case_id)
            states[case.state] += 1
            if case.state == WAITING:
                for v in (extra.get("monitor") or {}).get("verdicts") or []:
                    if v.get("loan_id") == loan_id:
                        verdicts[v.get("verdict")] += 1
            elif case.state == HANDED:
                handed_for[((extra.get("handover") or {}).get("needed") or "").strip()] += 1
            problems += check_case(case, extra)
    times.sort()
    return {"borrowers": len(svc.borrowers), "borrowers_with_loans": len(borrowers_with_loans),
            "loans": len(open_loans), "states": dict(states), "verdicts": dict(verdicts), "handed_for": dict(handed_for), "problems": problems,
            "seconds": round(time.time() - t0, 1), "per_case_ms": {"median": round(times[len(times) // 2] * 1000), "p95": round(times[int(len(times) * 0.95)] * 1000),
                                                                 "max": round(times[-1] * 1000)} if times else {}}


def write_report(r: dict) -> None:
    ok = not r["problems"]
    lines = [
        "# Refinance Monitor: batch run over every borrower (plan item 7.9)", "",
        "Every open loan of every borrower in dataset v1 went through the whole app as a \"Should I switch lenders?\" case: the orchestrator, the "
        "Refinance Monitor, the Explainer, the number check and the SQLite store, on the labelled demo model (no AI called, nothing paid).", "",
        f"- Borrowers with an open loan: **{r['borrowers_with_loans']}**" + f" of **{r['borrowers']}**"
        + "; open loans run: **" + str(r["loans"]) + "**",
        "- How the cases ended: " + ", ".join(f"**{k.replace('_', ' ')}** {v}" for k, v in sorted(r["states"].items())),
        "- Verdicts shown for approval: " + (", ".join(f"**{k}** {v}" for k, v in sorted(r["verdicts"].items())) or "none"),
        "- Hand-overs, by what the person must give: " + ("; ".join(f"{k or '(nothing stated)'}: **{v}**" for k, v in sorted(r["handed_for"].items())) or "none"),
        f"- Crashes, unexpected problems, unexplained Switch verdicts or alerts: **{len(r['problems'])}**",
        f"- Runtime: **{r['seconds']} s** in all; per case median **{r['per_case_ms'].get('median')} ms**, 95th percentile **{r['per_case_ms'].get('p95')} ms**, slowest **{r['per_case_ms'].get('max')} ms**",
        "- Result: **" + ("clean: no crash, no unexplained alert" if ok else "PROBLEMS FOUND") + "**", "",
        "What counts as explained: a case waiting for approval has every number verified, a written explanation, one verdict for its loan with "
        "reasons and the estimate note, and a Switch also names its offer, its break-even month and a passed margin check from the engine. "
        "A hand-over states its reason and what the person must give.", "",
        "Scope, honestly: the demo model records the verdict the independent check gives, so this proves the app's whole path holds on every loan, "
        "not the AI's judgement; the verdicts are checked by `monitor_eval` (see accuracy-report.md), and the live AI is not measured here. "
        "The runtime is for the demo model on this machine: a live AI adds its own time to every step.", "",
    ]
    lines += [f"- {p}" for p in r["problems"][:30]]
    lines += ["", "Rebuild: `python -m loanpilot.agents.refinance_monitor.batch_run`.", ""]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    result = run()
    write_report(result)
    print({k: (v if not isinstance(v, list) else len(v)) for k, v in result.items()})
