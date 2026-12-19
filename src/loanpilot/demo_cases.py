"""The eight demo cases (DC01 to DC08), run end to end through the real backend and written to `demo-cases/`.

`demo-cases/cases.json` says, for each case, which borrower and loan, which event the person starts and the only values the person gives.
`run_case` starts the event through the backend exactly as the Events screen does (the same HTTP calls, the demo model, the real orchestrator,
agents, engine and database), waits for it to settle and gathers what the screens show. `write_all` writes one folder per case with a
`record.json` (what the app saved) and a `README.md` (the story, what to click, what the engine returned), and an index.

Every figure in a record or a README is copied from what the engine returned; this module calculates nothing. Times and run ids are left out, so
running a case again gives the same record unless the engine or the agents changed (a test checks this).
"""

from __future__ import annotations

import json
import tempfile
import time
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "demo-cases"
VOLATILE = {"at", "saved_at", "seq", "run_id", "checkpoint_id", "decision_id"}  # change from run to run


# ---------------------------------------------------------------- writing numbers the way the screens do (only the text is changed, never the value)
def inr(text) -> str:
    """'4259639.18' -> '₹42,59,639.18' (Indian digit grouping); text that is not a number is returned as it is."""
    s = str(text)
    try:
        Decimal(s)
    except Exception:
        return s
    sign = "-" if s.startswith("-") else ""
    whole, _, frac = s.lstrip("-").partition(".")
    head, tail = whole[:-3], whole[-3:]
    groups = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    if head:
        groups.insert(0, head)
    return f"{sign}₹{','.join(groups + [tail])}" + (f".{frac}" if frac else "")


def load_cases(folder: Path = FOLDER) -> dict:
    return json.loads((folder / "cases.json").read_text(encoding="utf-8"))


# ---------------------------------------------------------------- running one case through the backend
def _strip(value):
    """Drop what changes from run to run (times, run ids) so a record can be compared with the next run."""
    if isinstance(value, dict):
        return {k: _strip(v) for k, v in value.items() if k not in VOLATILE}
    if isinstance(value, list):
        return [_strip(v) for v in value]
    return value


def _trace(client, case_id: str) -> list[dict]:
    """The live trace in short: state changes, steps, tool calls (with what the agent asked for) and the number check."""
    out, kind = [], None
    with client.stream("GET", f"/api/cases/{case_id}/stream") as r:
        for line in r.iter_lines():
            if line.startswith("event:"):
                kind = line[7:].strip()
            elif line.startswith("data:") and kind:
                e = json.loads(line[6:])
                if kind == "case_state":
                    out.append({"state": f"{e['from'] or '-'} -> {e['to']}", "note": e["note"]})
                elif kind == "step":
                    out.append({"step": e["step"], "status": e["status"]})
                elif kind == "tool_call":
                    out.append({"agent": e["agent"], "tool": e["tool"], "asked_for": e["arguments"]})
                elif kind == "tool_error":
                    out.append({"agent": e.get("agent"), "tool_error": e.get("tool"), "message": e.get("error") or e.get("message")})
                elif kind == "blocked":
                    out.append({"blocked": True, "agent": e.get("agent")})
                elif kind == "number_check":
                    out.append({"number_check": "passed" if e["passed"] else "failed", "problems": e["problems"]})
    return out


def run_case(case: dict, *, data_dir: Path | None = None, svc=None, timeout: float = 120) -> dict:
    """Start the case's event as the Events screen does, wait, and gather everything the screens show about it."""
    from fastapi.testclient import TestClient

    from .backend.app import create_app
    from .service import LoanPilotService

    svc = svc or LoanPilotService()
    svc.person_facts.clear()  # nothing is carried over from another case: the person gives each value again
    data_dir = Path(data_dir) if data_dir else Path(tempfile.mkdtemp(prefix="lp-demo-"))
    client = TestClient(create_app(data_dir=data_dir, svc=svc, mode="demo"))  # always the labelled demo model, so a record never depends on an AI key
    try:
        gave = case.get("person_gives") or {}
        if "investment_return_pct" in gave:  # the same call the bonus box makes before it starts the case
            r = client.post("/api/facts/investment-return", json={"borrower_id": case["borrower_id"], "annual_return_pct": gave["investment_return_pct"], "return_basis": gave["return_basis"]})
            assert r.status_code == 200, r.text
        r = client.post("/api/events", json=case["event"])
        assert r.status_code == 202, r.text
        case_id = r.json()["case_id"]
        end, body = time.time() + timeout, None
        while time.time() < end:
            body = client.get(f"/api/cases/{case_id}").json()
            if not body["running"] and body["case"]["state"] not in ("new", "analysing"):
                break
            time.sleep(0.05)
        else:
            raise TimeoutError(f"{case['id']} did not settle")
        c, extra = body["case"], body["extra"] or {}
        loans = [case["loan_id"]] if case["loan_id"] else [row["loan_id"] for row in client.get(f"/api/borrowers/{case['borrower_id']}").json()["loans"]]
        record = {
            "case": case["id"], "title": case["title"], "mode": body["mode"], "event": case["event"], "person_gives": gave,
            "state": c["state"], "history": [{"from": h["from"], "to": h["to"], "by": h["by"], "note": h["note"]} for h in c["history"]],
            "proposal": c["proposal"], "extra": extra, "trace": _trace(client, case_id),
            "rules": {loan: client.get(f"/api/rules/{loan}").json() for loan in loans},
        }
        return _strip(record)
    finally:
        svc.person_facts.clear()
        client.close()


# ---------------------------------------------------------------- what each case shows, written from the record
def headline(rec: dict) -> list[str]:
    """The key figures of a case in plain words, each copied from the record (the engine's own text)."""
    x, p, out = rec["extra"], rec["proposal"] or {}, []
    verdicts = (x.get("monitor") or {}).get("verdicts") or []
    for v in verdicts:
        o = v.get("best_offer")
        line = f"Answer for {v['loan_id']}: **{v['verdict']}**."
        if o:
            be = o["break_even"]
            line += (f" Best offer {o['offer_id']} at {o['rate_pct']}% a year{' (a teaser)' if o.get('is_teaser') else ''}: switching costs {inr(be['switching_cost'])}, "
                     f"break-even in month {be['break_even_month']} of {be['months_left']}, saving {inr(be['total_saving'])} by the end of the loan.")
        else:
            line += " No offer passes the break-even check."
        out += [line] + [f"  - {r}" for r in v["reasons"]]
        if v.get("teaser_note"):
            out.append(f"  - {v['teaser_note']}")
    sc = x.get("scenarios") or {}
    for o in sc.get("options") or []:
        out.append(f"Option '{o['name']}' ({o['loan_id']}): EMI {inr(o['emi'])}, {o['months']} months left, interest {inr(o['total_interest'])}"
                   + (f", charges {inr(o['extra_cost'])}" if o.get("extra_cost") not in (None, "0", "0.00") else "") + ".")
    for c in sc.get("comparisons") or []:
        k = c["comparison"]
        out.append(f"Prepay or invest {inr(k['usable'])} on {c['loan_id']} at {c['assumed_return_pct']}% a year {c['return_basis']} (the person's own figure): "
                   f"prepaying leaves {inr(k['prepay_value'])} at the end of the loan (saves {inr(k['interest_saved'])} interest, {k['months_saved']} months sooner, charge {inr(k['charge'])}); "
                   f"investing leaves {inr(k['invest_value'])}.")
    for item in (x.get("planner") or {}).get("items") or []:
        for n, r in enumerate(item.get("ranking") or [], 1):
            f = r["figures"]
            out.append(f"Rank {n}: {r['loan_id']} returns {f['return_pct']}% a year after a {inr(f['charge'])} charge and saves {inr(f['interest_saved'])} interest on {inr(f['prepaid'])}.")
    for note in (x.get("planner") or {}).get("rule_notes") or []:
        out.append(f"Rule flag: {note}")
    for loan, r in rec["rules"].items():
        a, c = r["allowed"], r["contract"]
        out.append(f"Rules for {loan}: the rules allow a {a['part_prepayment_pct']}% part-prepayment charge, {a['foreclosure_pct']}% foreclosure and "
                   f"{'no lock-in' if not a['lock_in_end'] else 'lock-in until ' + a['lock_in_end']}; the contract says {c['part_prepayment_charge_pct']}%, {c['foreclosure_charge_pct']}% and {c['lock_in_months']} months"
                   + (f"; {len(r['breaches'])} term(s) break the rules." if r["breaches"] else "; nothing breaks the rules."))
    out.append(f"Recommended: **{p.get('recommended')}** (state: {rec['state']}; options offered: {'; '.join(p.get('options') or [])}).")
    return out


def readme(case: dict, rec: dict) -> str:
    gave = case.get("person_gives")
    lines = [f"# {case['id']}: {case['title']}", "",
             f"**Borrower** {case['borrower_id']}" + (f" · **Loan** {case['loan_id']}" if case["loan_id"] else " · all three loans") + f" · **Event** `{case['event']['event_type']}`", "",
             "## The story", "", case["story"], "", "## What it should conclude", "", case["should_conclude"], "",
             "## What you do on the screens", ""]
    lines += [f"{n}. {s}" for n, s in enumerate(case["steps"], 1)]
    lines += ["", "## What the person gives", ""]
    if gave:
        lines.append("Only what the person can give, never assumed: " + ", ".join(f"{k.replace('_', ' ')} = {v}" for k, v in gave.items()) + ".")
    else:
        lines.append("Nothing beyond choosing the loan: the engine checks every current offer itself.")
    lines += ["", "## What the app showed (from `record.json`)", "", f"Mode: {rec['mode']} (the scripted stand-in, because no AI key is set). Every figure below is the engine's.", ""]
    lines += [f"- {h}" if not h.startswith("  - ") else h for h in headline(rec)]
    lines += ["", "## Files", "", "- `record.json`: the case as the app saved it (state, proposal, the scenarios, the Monitor's evidence, the Planner's reasons, the explanation with its marked figures, the rules panel, the live trace).",
              "- `screens/`: screenshots of each screen for this case (made by `node scripts/check_demo_cases.js`).", ""]
    return "\n".join(lines)


def index(cases: dict, records: dict) -> str:
    lines = ["# Demo cases", "",
             "The eight demo cases, each run end to end through the real backend and screens (demo model, no AI key). One folder per case; each has a `README.md` (story, what to click, what the engine returned), a `record.json` (what the app saved) and `screens/` (screenshots).", "",
             "| Case | What it shows | Loan | Ends as | Recommended |", "|---|---|---|---|---|"]
    for c in cases["cases"]:
        rec = records[c["id"]]
        lines.append(f"| [{c['id']}]({c['id']}/README.md) | {c['title']} | {c['loan_id'] or 'all three loans'} | {rec['state'].replace('_', ' ')} | {(rec['proposal'] or {}).get('recommended')} |")
    lines += ["", f"{cases['person_gave']}", "",
              "## Run them again", "", "```bash",
              "python3 scripts/build_demo_cases.py          # run all eight and rewrite every README.md and record.json",
              "python3 -m pytest -q tests/demo_cases        # check each case still ends as its record says",
              "node scripts/check_demo_cases.js             # drive each case through the website, check every screen, save the screenshots",
              "```", ""]
    return "\n".join(lines)


def write_all(folder: Path = FOLDER, only: list[str] | None = None) -> dict:
    """Run every case (or the ones named) and write their folders and the index. Returns the records."""
    from .service import LoanPilotService

    cases, svc = load_cases(folder), LoanPilotService()
    records = {}
    for c in cases["cases"]:
        if only and c["id"] not in only:
            continue
        rec = run_case(c, svc=svc)
        records[c["id"]] = rec
        d = folder / c["id"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "record.json").write_text(json.dumps(rec, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
        (d / "README.md").write_text(readme(c, rec), encoding="utf-8")
    if not only:
        (folder / "README.md").write_text(index(cases, records), encoding="utf-8")
    return records
