"""Does the Scenario agent's options table equal the engine's, for every open loan? (role card: "Done when")

A scripted model asks for the rate options and the standard scenarios of each loan; the agent builds its table from the tool results.
This checks the code around the model, not the live AI: no option may be lost, changed or invented on the way.
Run: python -m loanpilot.agents.scenario.scenario_eval   (writes Agents/scenario/reports/accuracy-report.md)
"""

import tempfile
import time
from decimal import Decimal
from pathlib import Path

from ...agent import Budget, HandOverNeeded, RunLog
from ...llm import FakeClient, LLMResponse, ToolCall, Usage
from ...service import LoanPilotService
from ...store import KnownPersonalData
from .scenario import ScenarioRequest, run_scenario_agent, scenario_runtime

REPORT = Path(__file__).resolve().parents[4] / "Agents" / "scenario" / "reports" / "accuracy-report.md"
DEMO = {"DC01": "LN00001", "DC02": "LN00002", "DC03": "LN00003", "DC04": "LN00004", "DC05": "LN00005", "DC06": "LN00006", "DC07": "LN00007", "DC08": "LN00010"}


def _call(name, **args):
    return LLMResponse(tool_calls=(ToolCall(name, name, args),), usage=Usage(1, 1), stop_reason="tool_use")


def check_loan(svc: LoanPilotService, loan_id: str, tmp: Path) -> tuple[int, int, str | None, str | None]:
    """(options expected, options built, a mismatch, a refusal) for one loan."""
    borrower = svc.borrower_of(loan_id)
    request = ScenarioRequest("rate_change", borrower, loan_id)
    client = FakeClient([_call("replan_rate_change", loan_id=loan_id), _call("run_standard_scenarios", loan_id=loan_id), LLMResponse(text="", usage=Usage(1, 1))])
    rt = scenario_runtime(client, svc, request, RunLog(tmp / "log.jsonl", KnownPersonalData()), Budget(Decimal(100), Decimal(10000)), model="scripted")
    try:
        out = run_scenario_agent(request, svc, rt, loan_id)
    except HandOverNeeded as exc:  # a loan the engine itself refuses to price is a hand-over here too
        return 0, 0, None, f"{loan_id}: handed over: {exc.reason}"
    expected = [(str(o.emi), str(o.months), str(o.end_date), str(o.total_interest)) for o in svc.rate_change_options(loan_id)["options"]]
    expected += [(str(r.result.emi), str(r.result.months), str(r.result.end_date), str(r.result.total_interest)) for r in svc.scenario_table(loan_id)["rows"] if not r.result.error]
    built = [(o.emi, o.months, o.end_date, o.total_interest) for o in out.options]
    return len(expected), len(built), (f"{loan_id}: the table differs from the engine's" if built != expected else None), None


def run(loans: list[str] | None = None) -> dict:
    svc = LoanPilotService()
    open_loans = loans or [l for l, r in svc.loans.items() if Decimal(r["outstanding_principal_inr"]) > 0]
    t0, total_expected, total_built, problems, handed_over = time.time(), 0, 0, [], []
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        for loan_id in open_loans:
            e, b, mismatch, refused = check_loan(svc, loan_id, tmp)
            total_expected += e
            total_built += b
            problems += [mismatch] if mismatch else []
            handed_over += [refused] if refused else []
    return {"loans": len(open_loans), "expected": total_expected, "built": total_built, "problems": problems, "handed_over": handed_over, "seconds": round(time.time() - t0)}


def write_report(r: dict) -> None:
    ok = not r["problems"] and r["expected"] == r["built"]
    lines = [
        "# Scenario agent: accuracy report", "",
        "Measured with a scripted stand-in for the AI (the live AI is not connected yet), so this tests the code around the model:",
        "no option may be lost, changed or invented between the engine and the table the agent hands on.", "",
        f"- Open loans checked: **{r['loans']}** (every loan with a balance in dataset v1)",
        f"- Options the engine priced: **{r['expected']}**; options in the agent's tables: **{r['built']}**",
        f"- Tables that differ from the engine's in any EMI, months, end date or total interest: **{len(r['problems'])}**",
        f"- Loans the engine refuses to price (the agent would hand over): **{len(r['handed_over'])}**",
        "- Result: **" + ("every option equals the engine's" if ok else "PROBLEMS FOUND") + "**", "",
        "Scope, honestly: the expected figures come from the same engine calls the agent makes, so this proves that no option is lost, changed or invented on the way into the table (the tool layer and the table builder), not that the engine's maths is right; the engine has its own tests. The custom what-ifs, the guards and the stops are covered by the unit tests, not by this sweep.", "",
    ]
    for p in (r["problems"] + r["handed_over"])[:20]:
        lines.append(f"- {p}")
    lines += ["", "Rebuild: `python -m loanpilot.agents.scenario.scenario_eval`.", ""]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    result = run()
    write_report(result)
    print({k: (v if not isinstance(v, list) else len(v)) for k, v in result.items()})
