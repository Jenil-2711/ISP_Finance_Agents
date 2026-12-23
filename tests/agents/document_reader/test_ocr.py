"""Ticket 08 (D-060): scanned letters, photos and scanned PDFs, read by OCR on this computer.

The clean-up rules are tested on their own; everything else reads real pictures made in code (`scans.py`) with the local OCR engine,
and is skipped where the engine is not installed. The full sweep over all 60 letters is `python -m loanpilot.agents.document_reader.scan_eval`.
"""

import base64
import io
from decimal import Decimal

import pytest

from loanpilot.agent import Budget, HandOverNeeded, RunLog
from loanpilot.agents.document_reader import ocr
from loanpilot.agents.document_reader.ocr import clean_line
from loanpilot.agents.document_reader.reader import KEYS, Letter, known_personal_data, letter_text, pdf_text, read_or_hand_over
from loanpilot.dataset.letters import LETTERS
from loanpilot.llm import FakeClient, LLMResponse, Usage
from loanpilot.runtime import AgentRuntime
from loanpilot.store import KnownPersonalData, Store
from loanpilot.tools import ToolRegistry


# ================================================================ the clean-up rules (no engine needed)
@pytest.mark.parametrize("raw, cleaned", [
    ("Rs..55,oo,0oo", "Rs. 55,00,000"),  # letter look-alikes in a number, and a doubled dot
    ("Loanamount sanctioned:Rs.7:10,000", "Loanamount sanctioned:Rs. 7,10,000"),  # a colon read for a comma inside an amount
    ("Loanamountsanctioned:Rs.:12,00,000", "Loanamountsanctioned:Rs. 12,00,000"),
    ("Processing fee: Rs. 11, 165 (plus GST)", "Processing fee: Rs. 11,165 (plus GST)"),
    ("Processing fee: Rs. 15;000 (plus GST)", "Processing fee: Rs. 15,000 (plus GST)"),
    ("Date:of sanction:10March2021", "Date:of sanction:10 March 2021"),
    ("Dateof sanction:10'March:2021", "Dateof sanction:10 March 2021"),
    ("First EMlisdueon:5April:2021.", "First EMlisdueon:5 April 2021."),
    ("FirstEMlisdueon.5 October 2025.", "FirstEMlisdueon 5 October 2025."),
    ("Tenure:300months", "Tenure:300 months"),
    ("Tenure: 96.months", "Tenure: 96 months"),
    ("Part-prepayment charge: 0.50%.of the amount", "Part-prepayment charge: 0.50% of the amount"),
    ("Repo Rate+3.40%per annum", "Repo Rate+3.40% per annum"),
    ("Lender's MCLR: MCLR +: 1.85% per annum", "Lender's MCLR: MCLR + 1.85% per annum"),
    ("Purpose.of.loan:foryour.personal.use", "Purpose of loan:foryour personal use"),
    ("SparrowSmall Finance Bank", "Sparrow Small Finance Bank"),
    ("DearRaviKumar,", "Dear Ravi Kumar,"),
    ("Loan acc0unt number", "Loan account number"),
    ("L0an account number", "Loan account number"),
    ("Lock-in'period: 6 months.", "Lock-in period: 6 months."),
    ("Nopart-prepaymentchargeapplies", "No part-prepaymentchargeapplies"),
    ("due on 5th April 2021", "due on 5th April 2021"),  # an ordinal stays whole
])
def test_the_clean_up_undoes_known_ocr_slips(raw, cleaned):
    assert clean_line(raw) == cleaned


@pytest.mark.parametrize("text", [
    "PAN: DFHLN0001B", "IFSC SBIN0001234", "Reference: SL0001", "ravi.kumar@gmail.com", "the Lender's Reference Rate",
    "Rs. 5,000 300 months",  # never joined across a bare space: that could make a wrong amount look right
    "Rs. 15,000.50 plus GST", "Note: notice period",
])
def test_the_clean_up_leaves_codes_names_and_real_text_alone(text):
    assert clean_line(text) == text


# ================================================================ reading pictures (needs the engine)
needs_ocr = pytest.mark.skipif(__import__("importlib").util.find_spec("rapidocr_onnxruntime") is None, reason="the OCR engine is not installed")
SL1 = pdf_text(LETTERS / "SL0001.pdf")


@pytest.fixture(scope="module")
def pictures():
    from loanpilot.agents.document_reader.scans import letter_image, scanned_pdf, split_pages

    clean = letter_image(SL1, "clean")
    return {"clean": clean, "rough": letter_image(SL1, "rough"), "pdf": scanned_pdf([clean]), "pages": split_pages(clean)}


def read(tmp_path, source):
    client = FakeClient([__import__("loanpilot.agents.document_reader.offline_reader", fromlist=["letter_model"]).letter_model(),
                         LLMResponse(text="done", usage=Usage(1, 1))])

    def make(known):
        return AgentRuntime(client, ToolRegistry(), RunLog(tmp_path / "log.jsonl", known), Budget(Decimal(5), Decimal(5)), known, model="m")

    return read_or_hand_over(source, make, "r", Store(tmp_path / "s"), RunLog(tmp_path / "h.jsonl", KnownPersonalData())), client


@needs_ocr
@pytest.mark.parametrize("kind, pages", [("clean", 1), ("rough", 1), ("pdf", 1), ("pages", 2)])
def test_a_photo_a_rough_photo_a_scanned_pdf_and_two_photos_are_all_read_as_a_scan(pictures, kind, pages):
    letter = letter_text(pictures[kind])
    assert letter.scanned and letter.pages == pages and letter.confidence >= ocr.MIN_CONFIDENCE
    assert "Rs. 55,00,000" in letter.text and "Sparrow Small Finance Bank" in letter.text  # the amount and the lender, as the letter has them


def test_a_text_pdf_is_still_read_from_its_text_not_by_ocr():
    letter = letter_text(LETTERS / "SL0001.pdf")
    assert not letter.scanned and letter.confidence is None and letter.text == SL1


@needs_ocr
@pytest.mark.parametrize("kind", ["clean", "rough", "pages"])
def test_every_field_of_a_photographed_letter_is_found_and_right(tmp_path, pictures, kind):
    from loanpilot.agents.document_reader.reader_eval import LOANS, _expected, _same

    out, _ = read(tmp_path, pictures[kind])
    want = _expected(LOANS["SL0001"])
    assert out.draft is not None, out.handover
    wrong = [(k, out.draft.fields[k].value, out.draft.fields[k].status) for k in KEYS
             if not (_same(k, out.draft.fields[k].value, want[k]) and out.draft.fields[k].status == "found")]
    assert wrong == []


@needs_ocr
def test_nothing_personal_from_the_picture_reaches_the_ai(tmp_path, pictures):
    out, client = read(tmp_path, pictures["rough"])
    sent = client.everything_sent
    assert client.calls and not any(v in sent for v in ("Ravi", "Kumar", "DFHLN0001B", "000000007919"))


def test_a_pan_the_scan_misread_is_still_hidden_from_the_ai():
    """OCR can read the PAN's 0s as Os; the PAN pattern then misses it, so on a scan whatever follows a personal label is hidden too."""
    from loanpilot.privacy import mask

    text = "Borrower: Ravi Kumar\nPAN: DFHLNOOO1B\nAadhaar no. 2345 6789 O123\nMobile: 98765 4321O\nLoan amount sanctioned: Rs. 55,00,000"
    known = known_personal_data(Letter(text, scanned=True))
    masked = mask(text, known.names, known.addresses).text
    assert not any(v in masked for v in ("DFHLNOOO1B", "2345 6789 O123", "98765 4321O", "Ravi", "Kumar")) and "55,00,000" in masked
    assert known_personal_data(Letter(text)).names == ("Kumar", "Ravi", "Ravi Kumar")  # a text PDF keeps the pattern masker alone


# ================================================================ what must hand over, never be guessed
def _png(img) -> bytes:
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


@needs_ocr
def test_a_blank_photo_or_one_with_no_letter_hands_over_asking_for_a_clearer_picture():
    from PIL import Image

    with pytest.raises(HandOverNeeded) as e:
        letter_text(_png(Image.new("L", (1240, 1754), 255)))
    assert "no readable text" in e.value.reason and "clearer photo" in e.value.needed


@pytest.mark.parametrize("pages, words", [
    ([b"\xff\xd8\xff" + b"not a jpeg" * 20], "could not be read as a picture"),
    ([b"\x89PNG\r\n\x1a\n"] * 6, "at most 5 pages"),
    ([b"\xff\xd8\xff..", (LETTERS / "SL0001.pdf").read_bytes()], "all be photos"),
])
def test_a_broken_picture_too_many_pages_or_a_pdf_among_photos_hands_over(pages, words, monkeypatch):
    monkeypatch.setattr(ocr, "_engine", lambda: object())  # the checks come before the engine reads anything
    with pytest.raises(HandOverNeeded) as e:
        letter_text(pages if len(pages) > 1 else pages[0])
    assert words in e.value.reason


def test_without_the_ocr_engine_a_scan_hands_over_saying_what_to_upload_instead(monkeypatch):
    import builtins

    real = builtins.__import__
    monkeypatch.setattr(ocr, "_ENGINE", None)
    monkeypatch.setattr(builtins, "__import__", lambda name, *a, **k: (_ for _ in ()).throw(ImportError(name)) if name == "rapidocr_onnxruntime" else real(name, *a, **k))
    with pytest.raises(HandOverNeeded) as e:
        letter_text(b"\x89PNG\r\n\x1a\n" + b"0" * 100)
    assert "not installed" in e.value.reason and 'selected with the mouse' in e.value.needed


def test_a_file_that_is_neither_a_pdf_nor_a_photo_hands_over():
    with pytest.raises(HandOverNeeded) as e:
        letter_text(b"GIF89a this is not a letter")
    assert "could not be read as a PDF or a photo" in e.value.reason


# ================================================================ the screen's routes
@pytest.fixture
def web():
    from fastapi.testclient import TestClient

    from loanpilot.agents.document_reader.webapp import app

    return TestClient(app)


@needs_ocr
def test_uploading_a_photo_or_several_pages_reads_them_and_says_it_was_a_scan(web, pictures):
    one = web.post("/api/read", content=pictures["clean"]).json()
    assert one["scanned"] and one["pages"] == 1 and all(f["status"] == "found" for f in one["fields"]) and "55,00,000" in one["letter"]
    two = web.post("/api/read-pages", json={"pages": [base64.b64encode(p).decode() for p in pictures["pages"]]}).json()
    assert two["scanned"] and two["pages"] == 2 and all(f["status"] == "found" for f in two["fields"])
    pdf = web.post("/api/read-sample/SL0001").json()
    assert pdf["scanned"] is False  # a text PDF is not called a scan


def test_badly_sent_pages_are_refused_not_a_server_error(web):
    assert web.post("/api/read-pages", json={"pages": ["not base64!"]}).status_code == 422
    assert web.post("/api/read-pages", json={"nothing": []}).status_code == 422


@needs_ocr
def test_the_scan_demos_are_listed_and_read(web):
    assert {"scan", "rough-scan"} <= set(web.get("/api/demos").json())
    d = web.post("/api/demo/scan").json()
    assert d["scanned"] and all(f["status"] == "found" for f in d["fields"])
