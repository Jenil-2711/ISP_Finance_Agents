"""The eight demo cases (DC01 to DC08), end to end through the real backend: borrower and loan from dataset v1, the event started as the Events
screen starts it, the agents, the engine, the database and the live trace. Each case must end where its stored record says, and must show what
the plan says it shows (plan section L7). If the engine or an agent changes a figure, a record goes stale: run `python3 scripts/build_demo_cases.py`,
read the difference and commit the new record on purpose.
"""

import json
from decimal import Decimal

import pytest

from loanpilot.demo_cases import FOLDER, load_cases, readme, run_case
from loanpilot.service import LoanPilotService

CASES = {c["id"]: c for c in load_cases()["cases"]}
IDS = sorted(CASES)


@pytest.fixture(scope="module")
def svc():
    return LoanPilotService()


@pytest.fixture(scope="module")
def records(svc, tmp_path_factory):
    return {i: run_case(CASES[i], svc=svc, data_dir=tmp_path_factory.mktemp(i)) for i in IDS}


def stored(case_id):
    return json.loads((FOLDER / case_id / "record.json").read_text(encoding="utf-8"))


# ---------------------------------------------------------------- the folder holds all eight, together
def test_all_eight_cases_are_stored_together_in_one_folder():
    assert IDS == [f"DC0{n}" for n in range(1, 9)]
    for i in IDS:
        for name in ("README.md", "record.json"):
            assert (FOLDER / i / name).is_file(), f"{i}/{name} is missing: run python3 scripts/build_demo_cases.py"
    index = (FOLDER / "README.md").read_text(encoding="utf-8")
    assert all(f"[{i}]({i}/README.md)" in index for i in IDS)


@pytest.mark.parametrize("case_id", IDS)
def test_each_case_ends_exactly_as_its_stored_record_says(records, case_id):
    assert records[case_id] == stored(case_id), f"{case_id} no longer matches demo-cases/{case_id}/record.json: run python3 scripts/build_demo_cases.py, read the difference, and commit it on purpose"


@pytest.mark.parametrize("case_id", IDS)
def test_each_readme_is_the_one_written_from_its_record(records, case_id):
    assert (FOLDER / case_id / "README.md").read_text(encoding="utf-8") == readme(CASES[case_id], stored(case_id))


# ---------------------------------------------------------------- what every case must keep true
@pytest.mark.parametrize("case_id", IDS)
def test_every_case_stops_for_the_person_and_nothing_is_decided_for_them(records, case_id):
    r = records[case_id]
    assert r["state"] == "waiting_for_approval" and r["mode"] == "demo"
    assert [h["to"] for h in r["history"]] == ["analysing", "waiting_for_approval"]  # no hand-over, no failure, no decision (the case opens as "new" before this list starts)
    assert r["proposal"]["recommended"] in r["proposal"]["options"] and r["proposal"]["explanation"]
    assert any(e.get("number_check") == "passed" for e in r["trace"]) and not any(e.get("blocked") or e.get("tool_error") for e in r["trace"])
    assert r["extra"]["currency"] == "rupees" and r["extra"]["paragraph_parts"]  # the explanation was written and its figures are the engine's


def test_a_value_only_the_person_can_give_is_given_in_the_case_never_assumed():
    for i in ("DC03", "DC04", "DC08"):
        assert CASES[i]["person_gives"] == {"amount_inr": CASES[i]["event"]["detail"]["amount"], "investment_return_pct": "7", "return_basis": "after tax"}
    assert CASES["DC07"]["person_gives"] == {"amount_inr": "100000"} and CASES["DC07"]["event"]["detail"]["amount"] == "100000"
    for i in ("DC01", "DC02", "DC05", "DC06"):
        assert "person_gives" not in CASES[i]


def test_without_the_return_a_prepayment_case_stops_and_asks_for_it(svc, tmp_path):
    case = {k: v for k, v in CASES["DC04"].items() if k != "person_gives"}
    r = run_case(case, svc=svc, data_dir=tmp_path)
    assert r["state"] == "handed_over" and r["extra"]["needs"][0]["kind"] == "investment_return"


# ---------------------------------------------------------------- what each case shows (plan section L7)
def verdict(r):
    return r["extra"]["monitor"]["verdicts"][0]


def test_dc01_switching_pays_and_the_break_even_comes_early(records):
    v = verdict(records["DC01"])
    assert v["verdict"] == "Switch" and v["best_offer"]["break_even"]["break_even_month"] == 15 and v["best_offer"]["margin"]["passed"]
    assert records["DC01"]["proposal"]["recommended"] == "LN00001: Switch"


def test_dc02_staying_is_right_because_the_saving_never_covers_the_costs(records):
    v = verdict(records["DC02"])
    assert v["verdict"] == "Stay" and v["best_offer"] is None and records["DC02"]["proposal"]["recommended"] == "LN00002: Stay"


def test_dc03_the_prepayment_charge_the_rules_allow_is_shown(records, svc):
    r = records["DC03"]
    prepay = next(o for o in r["extra"]["scenarios"]["options"] if o["name"] == "prepay, keep the EMI, finish sooner")
    assert prepay["extra_cost"] == "3966.19"  # 3.5% plus 18% GST, taken out of the 1,00,000 (D-054), the engine's own figure
    rules = r["rules"]["LN00003"]
    assert rules["allowed"]["part_prepayment_pct"] == "3.50" and rules["contract"]["part_prepayment_charge_pct"] == "3.50" and rules["breaches"] == []
    assert "₹3,966.19" in r["proposal"]["explanation"]  # the explanation says it too, in the engine's own figure


def test_dc04_prepay_and_invest_are_side_by_side_with_the_persons_own_return(records, svc):
    c = records["DC04"]["extra"]["scenarios"]["comparisons"][0]
    assert (c["assumed_return_pct"], c["return_basis"]) == ("7", "after tax")
    svc.give_investment_return("B0004", Decimal("7"), "after tax")
    try:
        engine = svc.prepay_or_invest("LN00004", Decimal("300000"))["comparison"]
    finally:
        svc.person_facts.clear()
    k = c["comparison"]
    assert (k["prepay_value"], k["invest_value"], k["interest_saved"]) == (str(engine.prepay_value), str(engine.invest_value), str(engine.interest_saved))
    assert records["DC04"]["proposal"]["recommended"] == "prepay, keep the EMI, finish sooner"
    assert any("7% (after tax) was given by the person" in a for a in records["DC04"]["extra"]["scenarios"]["assumptions"])


def test_dc05_the_loan_really_runs_171_more_months_not_162_and_the_options_are_offered(records):
    options = {o["name"]: o for o in records["DC05"]["extra"]["scenarios"]["options"]}
    assert options["base case"]["months"] == "171" and options["keep the EMI, change the tenure"]["months"] == "171"
    assert options["keep the end date, raise the EMI"]["emi"] == "38367.77" and records["DC05"]["proposal"]["recommended"] == "keep the end date, raise the EMI"
    assert "162" not in {o["months"] for o in options.values() if o["name"] in ("base case", "keep the EMI, change the tenure")}


def test_dc06_the_teaser_is_named_with_its_fee_and_the_discounts_terms(records):
    v = verdict(records["DC06"])
    assert v["verdict"] == "Stay" and "teaser" in v["teaser_note"] and "₹15,000" in v["teaser_note"] and "rests on the teaser's terms" in v["teaser_note"]
    assert records["DC06"]["proposal"]["recommended"] == "LN00006: Stay"


def test_dc07_the_personal_loan_comes_first_and_the_ranking_is_the_engines_own(records, svc):
    item = records["DC07"]["extra"]["planner"]["items"][0]
    engine = svc.prepayment_priority("B0007", Decimal("100000"))["ranked"]
    assert [r["loan_id"] for r in item["ranking"]] == [r.loan_id for r in engine] and item["ranking"][0]["loan_id"] == "LN00009"  # the 20.45% personal loan
    assert [r["figures"]["return_pct"] for r in item["ranking"]] == [str(r.return_pct) for r in engine]
    assert records["DC07"]["proposal"]["recommended"] == "put the money into LN00009" and set(records["DC07"]["rules"]) == {"LN00007", "LN00008", "LN00009"}


def test_dc08_the_business_loans_charges_and_lock_in_are_flagged_as_breaking_rule_r5(records):
    r = records["DC08"]
    notes = r["extra"]["planner"]["rule_notes"]
    assert len(notes) == 3 and all("R5" in n and "not a legal finding" in n for n in notes)
    panel = r["rules"]["LN00010"]
    assert [b["rule_id"] for b in panel["breaches"]] == ["R5", "R5", "R5"] and panel["allowed"]["part_prepayment_pct"] == "0" and panel["allowed"]["lock_in_end"] is None
    assert panel["contract"] == {"part_prepayment_charge_pct": "3.50", "foreclosure_charge_pct": "3.50", "lock_in_months": "6"}
    prepay = next(o for o in r["extra"]["scenarios"]["options"] if o["name"] == "prepay, keep the EMI, finish sooner")
    assert prepay["extra_cost"] == "0.00"  # the plan uses the charge the rules allow, not the contract's


@pytest.mark.parametrize("case_id", ["DC03", "DC04", "DC08"])
def test_the_options_and_the_prepay_or_invest_comparison_agree_on_the_charge_and_on_what_the_amount_means(records, case_id):
    """D-054: the amount is all the money spent, charge included, in every tool, so the same case never shows two different charges."""
    x = records[case_id]["extra"]["scenarios"]
    k = x["comparisons"][0]["comparison"]
    for name in ("prepay, keep the EMI, finish sooner", "prepay, keep the tenure, lower EMI"):
        option = next(o for o in x["options"] if o["name"] == name)
        assert Decimal(option["extra_cost"]) == Decimal(k["charge"])  # one charge for one prepayment
    assert Decimal(k["usable"]) == Decimal(CASES[case_id]["person_gives"]["amount_inr"])  # all of the person's money
    assert Decimal(k["usable"]) - (Decimal(k["prepaid"]) + Decimal(k["charge"])) in (Decimal("0"), Decimal("0.01"))  # what reaches the loan plus the charge is that amount
