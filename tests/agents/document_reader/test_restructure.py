"""A letter laid out differently from the sample letters is read as well (D-072): the reading order is rebuilt from the layout, labels are
joined to their values, and the demo reader reads forms and tables. Nothing is added to the letter, and nothing is calculated."""

import math
import tempfile
from decimal import Decimal
from pathlib import Path

import pytest

from loanpilot.agent import Budget, RunLog
from loanpilot.agents.document_reader.offline_reader import letter_model, read_form
from loanpilot.agents.document_reader.reader import KEYS, _supports, dates_in, letter_text, read_or_hand_over
from loanpilot.agents.document_reader.restructure import label_of, pair_labels, rows_from_boxes
from loanpilot.llm import FakeClient, LLMResponse, Usage
from loanpilot.runtime import AgentRuntime
from loanpilot.store import KnownPersonalData, Store
from loanpilot.tools import ToolRegistry

@pytest.fixture(autouse=True)
def switched_on(monkeypatch):
    """The feature is off by default (it waits for a plan upgrade on the hosted website); these tests switch it on."""
    monkeypatch.setenv("LOANPILOT_LAYOUT_RESTRUCTURE", "1")


def test_it_is_off_unless_switched_on_and_then_the_reader_works_as_before(monkeypatch):
    from loanpilot.agents.document_reader import restructure

    monkeypatch.delenv("LOANPILOT_LAYOUT_RESTRUCTURE")
    assert not restructure.enabled()
    text = "Loan sanction letter, tenure and interest below.\nSanctioned Amount\nRs. 45,00,000"
    assert letter_text(text).text == text  # nothing joined
    assert not any(e.get("value") == "4500000" for e in __import__("loanpilot.agents.document_reader.offline_reader", fromlist=["read_letter"]).read_letter(text))
    monkeypatch.setenv("LOANPILOT_LAYOUT_RESTRUCTURE", "1")
    assert restructure.enabled() and "Sanctioned Amount Rs. 45,00,000" in letter_text(text).text


needs_ocr = pytest.mark.skipif(__import__("importlib").util.find_spec("rapidocr_onnxruntime") is None, reason="the OCR engine is not installed")


def words(text):
    return sorted(text.split())


# ---------------------------------------------------------------- labels and values on different lines
def test_a_label_alone_on_its_line_is_joined_to_the_value_under_it():
    text = "HOME LOAN SANCTION LETTER\nSanctioned Amount\nRs. 45,00,000\nRepayment Period:\n240 months\nLender\nMeridian Demo Bank\nThank you."
    out = pair_labels(text)
    assert out.split("\n") == ["HOME LOAN SANCTION LETTER", "Sanctioned Amount Rs. 45,00,000", "Repayment Period: 240 months",
                               "Lender Meridian Demo Bank", "Thank you."]
    assert words(out) == words(text)  # the same words, nothing added or dropped


def test_a_table_read_column_by_column_is_paired_one_to_one():
    text = "Key terms\nLoan Amount\nTenure\nROI\nProcessing Fee\nRs. 12,00,000\n84 months\nMCLR + 1.85% (Floating)\nRs. 5,900\nEnd"
    assert pair_labels(text).split("\n") == ["Key terms", "Loan Amount Rs. 12,00,000", "Tenure 84 months", "ROI MCLR + 1.85% (Floating)",
                                             "Processing Fee Rs. 5,900", "End"]


def test_the_sample_letters_wording_is_left_exactly_as_it_was():
    from loanpilot.agents.document_reader.reader import pdf_text
    from loanpilot.dataset.letters import LETTERS

    for letter in sorted(LETTERS.glob("*.pdf"))[:10]:
        raw = __import__("pypdf").PdfReader(str(letter))
        plain = "\n".join(p.extract_text() or "" for p in raw.pages)
        assert pdf_text(letter) == plain


@pytest.mark.parametrize("line, field", [
    ("Sanctioned Amount: Rs. 45,00,000", "amount"), ("2. Repayment Period - 240 months", "tenure"), ("ROI | 8.65% p.a. (Fixed)", "rate"),
    ("Pre-closure Charges: Nil", "foreclosure_charge"), ("FirstEMlDate 05-Jan-2027", "first_emi_date"), ("Lock in period Nil", "lock_in"),
    ("Interest Reset Frequency: Quarterly", "reset"), ("Type of Interest Rate: Floating", "rate_type"), ("Date of Sanction 19/11/2026", "sanction_date"),
])
def test_the_usual_wordings_of_a_label_are_recognised(line, field):
    assert label_of(line)[0] == field


def test_a_sentence_that_only_mentions_a_word_is_not_a_label():
    assert label_of("We are pleased to inform you that your loan is approved.") is None
    assert label_of("The tenure may be changed by the bank.") is None or label_of("The tenure may be changed by the bank.")[0] != "tenure"


# ---------------------------------------------------------------- rows from where the text sits on a scanned page
def box(x, y, w, h, text, tilt=0.0):
    """An OCR box: four corners clockwise from the top left, turned by `tilt` radians about the page's origin."""
    pts = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
    c, s = math.cos(tilt), math.sin(tilt)
    return [[(px * c - py * s, px * s + py * c) for px, py in pts], text, 0.9]


def test_a_label_and_a_taller_value_on_the_same_row_stay_together():
    result = [box(150, 1000, 400, 40, "Sanctioned Amount"), box(1250, 990, 500, 60, "Rs. 45,00,000"),
              box(150, 1120, 400, 40, "Repayment Period"), box(1250, 1110, 300, 60, "240 months")]
    assert rows_from_boxes(result, 2480) == ["Sanctioned Amount Rs. 45,00,000", "Repayment Period 240 months"]


def test_a_tilted_photo_is_straightened_before_the_rows_are_made():
    t = math.radians(3)  # 3 degrees: across 1,100 pixels a row drops about 58 pixels, more than a line
    rows = [("Lender", "Meridian Demo Bank"), ("Sanctioned Amount", "Rs. 45,00,000"), ("Repayment Period", "240 months"), ("Moratorium", "Nil")]
    result = []
    for k, (label, value) in enumerate(rows):
        y = 800 + 70 * k
        result += [box(150, y, 900, 40, f"{label} of the loan as stated", t), box(1250, y, 900, 40, value, t)]
    assert rows_from_boxes(result, 2480) == [f"{label} of the loan as stated {value}" for label, value in rows]


def test_two_columns_of_text_are_read_one_after_the_other():
    left = ["We are pleased to tell you that", "your application for a home loan", "has been approved on the terms", "set out in the panel on the right."]
    right = ["Sanctioned Amount", "Rs. 45,00,000", "Repayment Period", "240 months"]
    result = [box(150, 600 + 70 * k, 1000, 40, t) for k, t in enumerate(left)] + [box(1400, 600 + 70 * k, 600, 40, t) for k, t in enumerate(right)]
    assert rows_from_boxes(result, 2480) == left + right


def test_a_form_of_short_labels_and_values_is_not_mistaken_for_two_columns():
    rows = [("Lender", "Meridian Demo Bank"), ("Loan Amount", "Rs. 45,00,000"), ("Tenure", "240 months"), ("ROI", "8.65% (Fixed)"), ("Lock-in", "Nil")]
    result = []
    for k, (label, value) in enumerate(rows):
        result += [box(150, 600 + 80 * k, 300, 40, label), box(1300, 600 + 80 * k, 500, 40, value)]
    assert rows_from_boxes(result, 2480) == [f"{l} {v}" for l, v in rows]


# ---------------------------------------------------------------- reading a form, and its proof
@pytest.mark.parametrize("cite, value", [("Date of Sanction 19/11/2026", (2026, 11, 19)), ("First EMI 05-Jan-2027", (2027, 1, 5)),
                                         ("sanctioned on January 5, 2027", (2027, 1, 5)), ("dated 2026-11-19", (2026, 11, 19)),
                                         ("on 19th November 2026", (2026, 11, 19))])
def test_dates_are_read_as_written_in_every_usual_form(cite, value):
    assert value in dates_in(cite)


def test_a_form_line_proves_its_value_and_an_unrelated_line_does_not():
    assert _supports("sanction_date", "2026-11-19", "Date of Sanction 19/11/2026")
    assert not _supports("sanction_date", "2026-11-19", "Date of Sanction 20/11/2026")
    assert _supports("reset", "3", "Reset Frequency Quarterly") and not _supports("reset", "6", "Reset Frequency Quarterly")
    assert _supports("rate_type", "floating", "ROI: RLLR + 2.10% (Variable)")


def test_the_demo_reader_reads_a_form_in_its_own_words_and_never_converts_units():
    text = "\n".join(["Loan Amount: Rs. 12,00,000", "Tenure: 7 years", "ROI: 9.10% p.a. (Fixed)", "Processing Fee: 1% of the loan amount",
                      "Part Prepayment Charges: 2%", "Foreclosure Charges: 4%", "Lock-in Period: 12 months", "First EMI Date: 05/01/2027"])
    got = read_form(text)
    assert got["amount"][0] == "1200000" and got["rate_type"][0] == "fixed" and got["rate"][0] == "9.10" and got["benchmark"][0] == "none"
    assert "tenure" not in got  # 7 years is never turned into 84 months: the person gives it
    assert "processing_fee" not in got  # a fee as a percent is not a rupee amount
    assert got["part_prepayment_charge"][0] == "2" and got["lock_in"][0] == "12" and got["first_emi_date"][0] == "2027-01-05"


# ---------------------------------------------------------------- the whole reader, on scans laid out unlike the sample letters
def read(source):
    tmp = Path(tempfile.mkdtemp())
    client = FakeClient([letter_model(), LLMResponse(text="done", usage=Usage(1, 1))])

    def make(known):
        return AgentRuntime(client, ToolRegistry(), RunLog(tmp / "l.jsonl", known), Budget(Decimal(5), Decimal(5)), known, model="m")

    return read_or_hand_over(source, make, "t", Store(tmp / "s"), RunLog(tmp / "h.jsonl", KnownPersonalData())), client


@needs_ocr
@pytest.mark.parametrize("layout", ["table", "stacked", "columns", "tilted"])
def test_a_scanned_form_laid_out_unlike_the_sample_letters_is_read_right(layout):
    from loanpilot.agents.document_reader.scans import FORM_EXPECTED, form_image

    out, client = read(form_image(layout))
    assert out.handover is None, out.handover and out.handover.reason
    d = out.draft
    for k in KEYS:
        f = d.fields[k]
        assert f.value == FORM_EXPECTED[k], (layout, k, f.value, f.status, f.reason)
        # every value is found, proven by a line of the letter; purpose is the person's to check: "Purchase of residential flat" never says "personal"
        assert f.status == ("uncertain" if k == "purpose" else "found"), (layout, k, f.status, f.reason)
    assert d.problems == ()
    seen = client.calls[0]["messages"][0]["content"]  # the AI sees each label next to its value
    assert "Sanctioned Amount Rs. 45,00,000" in seen and "Repayment Period 240 months" in seen


@needs_ocr
def test_the_restructured_text_is_the_letters_own_words():
    from loanpilot.agents.document_reader import ocr
    from loanpilot.agents.document_reader.scans import form_image

    img = form_image("stacked")
    restructured = letter_text(img).text
    assert words(restructured) == words(ocr.read_images([img]).text)  # pairing only joins lines: the same words
