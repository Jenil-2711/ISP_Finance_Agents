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


# ---------------------------------------------------------------- ticket 03: missing and uncertain fields stop and ask
def reader_text(tmp_path, text, **kw):
    client = FakeClient([letter_model(**kw), LLMResponse(text="done", usage=Usage(1, 1))])

    def make_runtime(known):
        return AgentRuntime(client, ToolRegistry(), RunLog(tmp_path / "log.jsonl", known), Budget(Decimal(5), Decimal(5)), known, model="m")

    return read_loan_papers(text, make_runtime, "run-text")


def letter_without(line_start):
    from loanpilot.reader import pdf_text
    text = pdf_text(LETTERS / "SL0001.pdf")
    kept = [l for l in text.splitlines() if not l.startswith(line_start)]
    assert len(kept) == len(text.splitlines()) - 1
    return "\n".join(kept)


def test_a_letter_that_does_not_state_a_field_gives_missing_and_no_value(tmp_path):
    draft = reader_text(tmp_path, letter_without("No part-prepayment charge applies."))
    f = draft.fields["part_prepayment_charge"]
    assert f.status == "missing" and f.value is None and f.citation == ""
    assert draft.fields["foreclosure_charge"].status == "found"  # the other fields are still read


def test_the_reader_never_writes_zero_or_a_default_for_a_missing_field(tmp_path):
    from loanpilot.reader import to_loan_record
    draft = reader_text(tmp_path, letter_without("No part-prepayment charge applies."))
    assert "part_prepayment_charge_pct" not in to_loan_record(draft.fields)  # nothing defaulted in the record
    # even if the model supplies a value for a field it marked missing, code drops it
    from loanpilot.reader import _build_draft
    d = _build_draft([{"name": "lock_in", "status": "missing", "value": "0", "citation": "x"}], "")
    assert d.fields["lock_in"].value is None


def test_an_ambiguous_sentence_gives_uncertain_with_the_reason(tmp_path):
    draft = reader_text(tmp_path, __import__("loanpilot.reader", fromlist=["pdf_text"]).pdf_text(LETTERS / "SL0001.pdf"), blur=("lock_in",))
    f = draft.fields["lock_in"]
    assert f.status == "uncertain" and f.reason and f.value == "0"
    assert [x.key for x in draft.open_items] == ["lock_in"]


def test_the_reply_lists_each_missing_field_in_plain_words(tmp_path):
    draft = reader_text(tmp_path, letter_without("No part-prepayment charge applies."), blur=("reset",))
    msg = draft.ask()
    assert "Part-prepayment charge" in msg and "Rate reset" in msg and "need these from you" in msg
    assert not draft.confirmable


def test_insisting_gets_an_explanation_and_the_agent_still_does_not_continue(tmp_path):
    draft = reader_text(tmp_path, letter_without("No part-prepayment charge applies."))
    r = draft.carry_on_anyway()
    assert r.refused and "false" in r.explanation and "Part-prepayment charge" in r.explanation and "even a zero" in r.explanation
    assert not draft.confirmable  # asking again changes nothing
    assert draft.carry_on_anyway().refused


def test_a_complete_draft_is_confirmable_and_nothing_is_refused(tmp_path):
    draft = reader_text(tmp_path, __import__("loanpilot.reader", fromlist=["pdf_text"]).pdf_text(LETTERS / "SL0001.pdf"))
    assert draft.confirmable and not draft.carry_on_anyway().refused
