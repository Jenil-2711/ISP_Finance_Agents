"""Reading a scanned sanction letter (photos or a scanned PDF): images in, letter text out, on this computer only (D-060).

The image never leaves the computer. RapidOCR, an offline engine whose models ship inside the package, reads it locally; only the text
goes on, through the same masking, screening and citation checks as a text-based PDF. The engine is an optional extra
(`pip install -e ".[ocr]"`); without it a scanned letter is handed over, asking for a PDF with selectable text, never guessed.

OCR misreads, so the text is cleaned by fixed rules that only undo known OCR slips and never add content:
  * a group of digits with letter look-alikes gets its digits back (Rs. 55,oo,0oo -> Rs. 55,00,000), and a rupee amount split by a
    stray mark is joined again (Rs.:7:10,000 or Rs. 11, 165 -> Rs. 7,10,000 and Rs. 11,165);
  * a dot standing for a space between two words, or after a number or a percent sign, becomes a space (Purpose.of.loan,
    96.months, 0.50%.of), except inside an email address; so does a stray apostrophe inside a word (Lock-in'period, never Lender's);
  * a missing space is put back between a lower-case word and a capitalised one (SparrowSmall), between a word and a number
    (10March2021, 300months) and after a percent sign; an all-capitals code such as a PAN or an IFSC is never split;
  * a month glued to its year by a stray mark gets its space (March:2021), and doubled dots collapse;
  * a form's "Nil" misread as Nit, NiI or Ni1 is read as Nil again.
A value is still "found" only if a quoted line of this text supports it (the same rule as a PDF); the screen says the letter was read
from a scan and asks the person to check every value against the paper.
"""

import io
import re
from dataclasses import dataclass

from ...agent import HandOverNeeded
from .restructure import enabled as restructure_on, rows_from_boxes

MAX_PAGES = 5
MAX_BYTES = 15 * 1024 * 1024  # one image or one PDF
MAX_PIXELS = 40_000_000  # a larger picture is refused, not decoded (a decompression bomb guard)
MIN_WIDTH = 2000  # small pictures are enlarged to about this width before reading: OCR needs letters of a readable size
MIN_CONFIDENCE = 0.60  # the engine's mean confidence below which the picture is too unclear to read reliably
MIN_CHARS = 40  # fewer readable characters than this: there is no letter to read
SKILL = "read-loan-document"
CLEARER = "upload a clearer photo or scan (flat, well lit, the whole page), or a text-based PDF"

_ENGINE = None


def _engine():
    """The OCR engine, loaded once. Missing: a hand-over that says how to install it."""
    global _ENGINE
    if _ENGINE is None:
        try:
            from rapidocr_onnxruntime import RapidOCR
        except ImportError as exc:
            raise HandOverNeeded("this is a photo or a scan, and reading pictures needs the OCR engine, which is not installed here", SKILL,
                                 'upload a PDF whose words can be selected with the mouse, such as the one your bank emailed') from exc
        _ENGINE = RapidOCR()  # the default settings: measured best on the sample scans (D-060)
    return _ENGINE


def available() -> bool:
    """Is the OCR engine installed here? Asked without loading it (the hosted website's free plan has no room for it)."""
    from importlib.util import find_spec

    return _ENGINE is not None or find_spec("rapidocr_onnxruntime") is not None


def is_image(data: bytes) -> bool:
    return data[:8] == b"\x89PNG\r\n\x1a\n" or data[:3] == b"\xff\xd8\xff"


@dataclass(frozen=True)
class OcrText:
    text: str  # cleaned, line by line, pages separated by a blank line
    confidence: float  # the engine's mean confidence over every line read
    pages: int


def _lines(result) -> list[str]:
    """The engine's boxes as lines of text, top to bottom and left to right (boxes on the same line are joined)."""
    boxes = []
    for box, text, score in result or []:
        ys, xs = [p[1] for p in box], [p[0] for p in box]
        boxes.append((min(ys), max(ys), min(xs), text.strip()))
    boxes.sort()
    lines: list[list] = []
    for top, bottom, left, text in boxes:
        mid = (top + bottom) / 2
        if lines and abs(lines[-1][0] - mid) < (bottom - top) / 2:
            lines[-1][1].append((left, text))
        else:
            lines.append([mid, [(left, text)]])
    return [" ".join(t for _, t in sorted(parts)) for _, parts in lines]


def read_images(images: list[bytes]) -> OcrText:
    """OCR one or more page images (PNG or JPEG bytes), in order. Raises HandOverNeeded for anything it cannot read reliably."""
    from PIL import Image

    if not images:
        raise HandOverNeeded("no page was given", SKILL, "upload the letter")
    if len(images) > MAX_PAGES:
        raise HandOverNeeded(f"a letter can have at most {MAX_PAGES} pages here, and {len(images)} were given", SKILL, f"upload at most {MAX_PAGES} pages")
    engine = _engine()
    import numpy as np

    pages, scores = [], []
    for n, data in enumerate(images, 1):
        if len(data) > MAX_BYTES:
            raise HandOverNeeded(f"page {n} is larger than 15 MB", SKILL, "upload a smaller photo or scan")
        try:
            img = Image.open(io.BytesIO(data))
            if img.width * img.height > MAX_PIXELS:
                raise HandOverNeeded(f"page {n} is too large a picture to read", SKILL, "upload a smaller photo or scan")
            img = img.convert("L")
        except HandOverNeeded:
            raise
        except Exception as exc:  # whatever a broken or booby-trapped picture raises (Pillow's own bomb error is a plain Exception): hand over, never a 500
            raise HandOverNeeded(f"page {n} could not be read as a picture", SKILL, "upload a JPG or PNG photo, or a PDF") from exc
        if img.width < MIN_WIDTH:
            factor = min(3.0, MIN_WIDTH / img.width)
            img = img.resize((round(img.width * factor), round(img.height * factor)), Image.LANCZOS)
        result, _ = engine(np.asarray(img))
        scores += [float(s) for _, _, s in result or []]
        rows = rows_from_boxes(result, img.width) if restructure_on() else _lines(result)  # restructured only when switched on (D-072)
        pages.append("\n".join(rows))
    text = clean("\n\n".join(pages))
    if len(re.sub(r"\s", "", text)) < MIN_CHARS:
        raise HandOverNeeded("no readable text was found in the picture", SKILL, CLEARER)
    confidence = sum(scores) / len(scores)
    if confidence < MIN_CONFIDENCE:
        raise HandOverNeeded("the picture is too unclear to read reliably", SKILL, CLEARER)
    return OcrText(text, round(confidence, 3), len(images))


# ---------------------------------------------------------------- cleaning the engine's text
_MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
_LOOKALIKE = str.maketrans({"O": "0", "o": "0", "I": "1", "l": "1", "|": "1", ";": ","})


def _digits(m: re.Match) -> str:
    token = m.group(0)
    return token.translate(_LOOKALIKE) if re.search(r"\d", token) else token


def _word_dots(token: str) -> str:
    return token if "@" in token else re.sub(r"(?<=[A-Za-z])\.(?=[A-Za-z])", " ", token)


def _rupees(m: re.Match) -> str:
    return "Rs. " + re.sub(r"[,:;'’]\s*", ",", m.group(1))


def clean_line(line: str) -> str:
    line = re.sub(r"\bRs[.:;,]*\s*(\d(?:\d|\.(?=\d)|[,:;'’]\s*(?=\d))*)", _rupees, line)  # Rs.:7:10,000 -> Rs. 7,10,000; Rs. 11, 165 -> Rs. 11,165; never across a bare space
    line = re.sub(r"(?<=[A-Za-z])0(?=[a-z])", "o", line)  # acc0unt, L0an -> account, Loan: a lone zero before lower-case letters is the letter o
    line = re.sub(r"(?<=[a-z])1(?=[a-z])", "l", line)  # ba1ance -> balance
    line = re.sub(r"(?<![A-Za-z])[0-9OoIl|][0-9OoIl|,.;]*[0-9OoIl|](?![A-Za-z])", _digits, line)  # 55,oo,0oo -> 55,00,000; 15;000 -> 15,000 (needs a real digit)
    line = " ".join(_word_dots(t) for t in line.split(" "))  # Purpose.of.loan -> Purpose of loan; never inside an email address
    line = re.sub(r"(?<=\d)['’](?=[A-Za-z])", " ", line)  # 10'March -> 10 March
    line = re.sub(r"(?<=\d)\.(?=[A-Z][a-z])", " ", line)  # 5.April -> 5 April (a decimal point has a digit after it)
    line = re.sub(r"(?<=\d)\.(?=[a-z]{3,})", " ", line)  # 96.months -> 96 months
    line = re.sub(r"(?<=%)\.(?=[a-z])", " ", line)  # 0.50%.of -> 0.50% of
    line = re.sub(r"(?<=[a-z])[.,](?=\d)", " ", line)  # due on.5 October -> due on 5 October (Rs. amounts were already spaced above)
    line = re.sub(r"\+\s*[:;.,]\s*(?=\d)", "+ ", line)  # MCLR +: 1.85% -> MCLR + 1.85%
    line = re.sub(r"\bNo(?=(?:part|fore|mora|lock)[a-z-])", "No ", line)  # Nopart-prepayment -> No part-prepayment: the "no" must be seen
    line = re.sub(r"(?<=[a-z])['’](?=[a-z])(?![st]\b)", " ", line)  # Lock-in'period -> Lock-in period; Lender's and don't stay
    line = re.sub(r"(?<=[a-z])(?=[A-Z][a-z])", " ", line)  # SparrowSmall -> Sparrow Small; a PAN or IFSC has no lower case
    line = re.sub(r"(?<=[A-Za-z][a-z])(?=\d)", " ", line)  # March2021, Tenure300 -> a space; SL0001 and PANs stay whole
    line = re.sub(r"(?<=\d)(?=[A-Za-z][a-z]{2,})(?!(?:st|nd|rd|th)\b)", " ", line)  # 10March, 300months -> a space; 5th stays
    line = re.sub(r"(?<=%)(?=[A-Za-z])", " ", line)  # 3.40%per -> 3.40% per
    line = re.sub(rf"(?<![A-Za-z])({_MONTHS})[:'’.,](?=\d)", r"\1 ", line)  # 5 April:2021 -> 5 April 2021
    line = re.sub(r"(?<!\.)\.\.(?!\.)", ".", line)  # Rs.. -> Rs.
    line = re.sub(r"(?<![A-Za-z])N[iíl1|][tlI1|](?![A-Za-z])", "Nil", line)  # Nit, NiI, Ni1 -> Nil: a form's "Nil" misread
    return re.sub(r"[ \t]+", " ", line).strip()


def clean(text: str) -> str:
    return "\n".join(clean_line(l) for l in text.split("\n"))
