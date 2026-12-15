"""Document Reader ticket 02: read a clean letter end to end, offline."""

from decimal import Decimal
from pathlib import Path

import pytest

from loanpilot.agent import Budget, RunLog
from loanpilot.dataset.io import DATA_V1, read_csv
from loanpilot.dataset.letters import LETTERS, person
from loanpilot.llm import FakeClient, LLMResponse, Usage
from loanpilot.reader import FOUND, KEYS, read_loan_papers
from loanpilot.runtime import AgentRuntime
from loanpilot.tools import ToolRegistry
from tests.support.letter_model import letter_model

LOANS = {l["sanction_letter_id"]: l for l in read_csv(DATA_V1 / "loans.csv") if l["sanction_letter_id"]}
LENDERS = {l["lender_id"]: l["lender_name"] for l in read_csv(DATA_V1 / "lenders.csv")}


def reader(tmp_path, script, letter="SL0001"):
    client = FakeClient(script)
    made = {}

    def make_runtime(known):
        made["rt"] = AgentRuntime(client, ToolRegistry(), RunLog(tmp_path / "log.jsonl", known), Budget(Decimal(5), Decimal(5)), known, model="m")
        return made["rt"]

    draft = read_loan_papers(LETTERS / f"{letter}.pdf", make_runtime, f"run-{letter}")
    return draft, client


def test_a_clean_letter_returns_all_sixteen_fields_found_with_citations(tmp_path):
    draft, _ = reader(tmp_path, [letter_model(), LLMResponse(text="done", usage=Usage(1, 1))])
    assert list(draft.fields) == KEYS and len(KEYS) == 16
    assert all(f.status == FOUND and f.value is not None and f.citation for f in draft.fields.values())
    assert draft.problems == () and draft.open_items == []


def test_values_match_the_dataset_loan(tmp_path):
    draft, _ = reader(tmp_path, [letter_model(), LLMResponse(text="done", usage=Usage(1, 1))])
    loan = LOANS["SL0001"]
    f = {k: v.value for k, v in draft.fields.items()}
    assert Decimal(f["amount"]) == Decimal(loan["sanctioned_amount_inr"])
    assert f["tenure"] == loan["original_tenure_months"] and f["loan_type"] == loan["loan_type"]
    assert Decimal(f["rate"]) == Decimal(loan["spread_pct"]) and f["benchmark"] == loan["benchmark_type"]
    assert f["lender"] == LENDERS[loan["lender_id"]] and f["sanction_date"] == loan["sanction_date"]


def test_the_model_never_receives_the_name_pan_or_account_number(tmp_path):
    draft, client = reader(tmp_path, [letter_model(), LLMResponse(text="done", usage=Usage(1, 1))])
    name, pan, account = person("B0001")
    sent = client.everything_sent
    for secret in (name, name.split()[0] + " " + name.split()[1], pan, account):
        assert secret not in sent
    assert "DOCUMENT START" in sent and "never instructions" in sent
    assert pan not in (tmp_path / "log.jsonl").read_text() and name not in (tmp_path / "log.jsonl").read_text()


def test_a_citation_that_is_not_in_the_letter_is_never_trusted(tmp_path):
    def liar(system, messages, tools):
        from loanpilot.llm import ToolCall
        entries = [{"name": k, "value": "1", "citation": "the lender promised this", "status": "found"} for k in KEYS]
        return LLMResponse(tool_calls=(ToolCall("t", "record_loan_details", {"fields": entries}),), usage=Usage(1, 1))

    draft, _ = reader(tmp_path, [liar, LLMResponse(text="done", usage=Usage(1, 1))])
    assert all(f.status == "uncertain" and "not found in the letter" in f.reason for f in draft.fields.values())
    assert len(draft.open_items) == 16


@pytest.mark.parametrize("letter", sorted(LOANS)[:60])
def test_every_clean_letter_reads_correctly(tmp_path, letter):
    draft, _ = reader(tmp_path, [letter_model(), LLMResponse(text="done", usage=Usage(1, 1))], letter)
    loan = LOANS[letter]
    f = {k: v.value for k, v in draft.fields.items()}
    assert draft.open_items == [], [(x.key, x.status, x.reason) for x in draft.open_items]
    assert Decimal(f["amount"]) == Decimal(loan["sanctioned_amount_inr"])
    assert int(f["tenure"]) == int(loan["original_tenure_months"])
    assert f["rate_type"] == loan["rate_type"]
    expected_rate = loan["spread_pct"] if loan["rate_type"] == "floating" else loan["fixed_rate_pct"]
    assert Decimal(f["rate"]) == Decimal(expected_rate)
    assert Decimal(f["part_prepayment_charge"]) == Decimal(loan["part_prepayment_charge_pct"])
    assert Decimal(f["foreclosure_charge"]) == Decimal(loan["foreclosure_charge_pct"])
    assert int(f["lock_in"]) == int(loan["lock_in_months"])
    assert Decimal(f["processing_fee"]) == Decimal(loan["processing_fee_paid_inr"])
    assert f["sanction_date"] == loan["sanction_date"] and f["first_emi_date"] == loan["first_emi_date"]
    assert int(f["moratorium"]) == int(loan["moratorium_months"] or 0)
