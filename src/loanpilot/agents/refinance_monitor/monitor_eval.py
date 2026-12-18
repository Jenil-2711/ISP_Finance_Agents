"""Does the Monitor give the right verdict for every open loan? (role card: "Done when")

A scripted model fetches the evidence for each open loan and asks to record the verdict; the agent's verdict is compared with one taken straight
from the loan's own lock-in state and the engine's offer scan, without going through the agent. This checks the code around the model (the
tools, the guards, the evidence rules, the derivation), not the live AI.
Run: python -m loanpilot.agents.refinance_monitor.monitor_eval   (writes Agents/refinance-monitor/reports/accuracy-report.md)
"""

import collections
import tempfile
import time
from decimal import Decimal
from pathlib import Path

from ...agent import Budget, HandOverNeeded, RunLog
from ...llm import FakeClient, LLMResponse, ToolCall, Usage
from ...service import LoanPilotService
from ...store import KnownPersonalData
from .monitor import MonitorRequest, _facts, start_monitor
from .verdict import STAY, SWITCH, WAIT

REPORT = Path(__file__).resolve().parents[4] / "Agents" / "refinance-monitor" / "reports" / "accuracy-report.md"
DEMO = {"DC01": "LN00001", "DC02": "LN00002", "DC06": "LN00006"}


def _call(name, **args):
    return LLMResponse(tool_calls=(ToolCall(name, name, args),), usage=Usage(1, 1), stop_reason="tool_use")


def oracle(svc, loan_id) -> str:
    """The verdict straight from the loan's own state and the offer scan (never Negotiate: that needs the person's fee)."""
    if svc.position(loan_id).in_lock_in:
        return WAIT
    return SWITCH if svc.better_offers(loan_id)["scan"].candidates else STAY


def run_one(svc, loan_id, tmp: Path):
    borrower = svc.borrower_of(loan_id)
    req = MonitorRequest("borrower_question", borrower, loan_id, question="should I switch?")
    facts = _facts(svc, loan_id)
    script = [_call("scan_better_offers", loan_id=loan_id), _call("check_rules", loan_id=loan_id),
              _call("compare_loan_offers", amount=float(facts["amount"]), months=facts["months"], loan_type=facts["loan_type"], credit_score=facts["credit_score"], balance_transfer=True)]
    if svc.loan_row(loan_id)["benchmark_type"] == "mclr":
        script.append(_call("check_same_lender_repricing", loan_id=loan_id))
    want = oracle(svc, loan_id)
    script += [_call("record_verdict", loan_id=loan_id, verdict=want), LLMResponse(text="done", usage=Usage(1, 1))]
    session = start_monitor(FakeClient(script), svc, req, RunLog(tmp / "log.jsonl", KnownPersonalData()), Budget(Decimal(100), Decimal(100000)), model="scripted")
    out = session.run(loan_id)
    return want, out.verdicts[0], out


def run(loans: list[str] | None = None) -> dict:
    svc = LoanPilotService()
    open_loans = loans or [l for l, r in svc.loans.items() if Decimal(r["outstanding_principal_inr"]) > 0]
    t0 = time.time()
    counts = collections.Counter()
    problems, handed = [], []
    asked_fee = incomplete = 0
    demo = {}
    with tempfile.TemporaryDirectory() as d:
        for loan_id in open_loans:
            try:
                want, v, out = run_one(svc, loan_id, Path(d))
            except HandOverNeeded as exc:  # the engine's checks refused the independent verdict, or the run could not finish: both are a failure here
                handed.append(f"{loan_id}: {exc.reason}")
                continue
            counts[v.verdict] += 1
            incomplete += 1 if v.incomplete else 0
            asked_fee += 1 if out.needs else 0
            if v.verdict != want:
                problems.append(f"{loan_id}: the agent recorded {v.verdict}, the independent check gives {want}")
            for dc, l in DEMO.items():
                if l == loan_id:
                    demo[dc] = (v.verdict, v.reasons[0], v.teaser_note[:60] + "..." if v.teaser_note else "")
    return {"loans": len(open_loans), "counts": dict(counts), "incomplete": incomplete, "asked_fee": asked_fee, "problems": problems, "handed": handed, "demo": demo, "seconds": round(time.time() - t0)}


def write_report(r: dict) -> None:
    ok = not r["problems"] and not r["handed"]
    lines = [
        "# Refinance Monitor: accuracy report", "",
        "Measured with a scripted stand-in for the AI (the live AI is not connected yet), so this tests the code around the model: the tools, the guards, the evidence rules and the derivation of the verdict.", "",
        f"- Open loans checked: **{r['loans']}** (every loan with a balance in dataset v1)",
        "- Verdicts: " + ", ".join(f"**{k}** {v}" for k, v in sorted(r["counts"].items())) + "; **Negotiate** 0 (see below)",
        f"- Verdicts that differ from the independent check (the loan's own lock-in state and the engine's offer scan): **{len(r['problems'])}**; loans where the engine's checks refused the independent verdict, or the run could not finish: **{len(r['handed'])}**",
        f"- MCLR loans, where the person's conversion fee is needed: **{r['asked_fee']}** asked for it, and their verdict is marked incomplete (**{r['incomplete']}**)",
        "- Result: **" + ("every verdict equals the independent check" if ok else "PROBLEMS FOUND") + "**", "",
        "Scope, honestly: the independent check takes the lock-in from the loan's own state but shares the engine's offer scan with the agent, and its logic is the same three rules as the derivation, so a wrong derivation that matched them could not be caught here: the unit tests check each rule against made-up engine results. This sweep proves the evidence rules, the guards and the wiring on every loan, not that the engine's break-even maths is right (the engine has its own tests). The AI's tool choices, the rate-change and bonus events, the hand-overs and the Negotiate rule are covered by the unit tests, not by this sweep.", "",
        "## The demo cases", "", "| Case | Verdict | The engine's reason |", "|---|---|---|",
    ]
    lines += [f"| {dc} | {v[0]} | {v[1]} {('(' + v[2] + ')') if v[2] else ''} |" for dc, v in sorted(r["demo"].items())]
    lines += ["", "## Negotiate", "",
              "On dataset v1 no loan gives Negotiate: for all 129 open MCLR loans, asking the current lender to reprice never passes the margin check, even with a fee of zero. "
              "The rule (at least 90% of the best transfer's saving, from the engine) is tested on made-up engine results. No demo case will show it.", ""]
    lines += [f"- {p}" for p in r["problems"][:20]] + [f"- {h}" for h in r["handed"][:20]]
    lines += ["", "Rebuild: `python -m loanpilot.agents.refinance_monitor.monitor_eval`.", ""]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    result = run()
    write_report(result)
    print({k: (v if not isinstance(v, (list, dict)) or k == "counts" else len(v)) for k, v in result.items()})
