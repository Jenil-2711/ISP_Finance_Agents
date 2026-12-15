"""Document Reader ticket 07: accuracy over all 60 letters and the difficult set."""

from loanpilot.agents.document_reader.reader_eval import run_accuracy


def test_every_clean_letter_matches_the_dataset_and_every_difficult_letter_is_handled():
    r = run_accuracy()
    assert r.clean_letters == 60
    assert r.fields_correct == r.fields_total == 960
    assert r.money_rate_correct == r.money_rate_total  # money, rate, date and month fields: 100%
    assert r.difficult_total >= 300 and r.difficult_ok == r.difficult_total, r.failures[:5]
    assert r.failures == []
