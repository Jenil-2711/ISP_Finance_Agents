"""Restructuring a letter's text before it is read, so a letter laid out differently from the sample letters is read as well (D-072).

The sample letters are written as sentences ("Loan amount sanctioned: Rs. ..."), one detail per line. Real letters are often forms and
tables, and the text a scan or a PDF gives back loses that layout: a label and its value land on different lines, a column of labels
comes out before the column of values, a tilted photo slopes across rows, and two columns of text get mixed. This module rebuilds the
reading order, in code, from two things only:
  * for a scan, where each piece of text sits on the page (the OCR engine's boxes): the page is straightened, the boxes are grouped
    into rows by the typical line height, and two real columns of text are read one after the other (`rows_from_boxes`);
  * for any letter, the shape of the lines: a label alone on its line is joined to the value on the next line, and a run of labels
    followed by the same number of values is paired one to one (`pair_labels`).
It only reorders the letter's own words and joins them with a space: it never adds, changes or drops a word, and never calculates.
The restructured text is the text the reader, the citation checks and the person all see, so every cited line is still in it.

Status: ON by default since D-084 (`enabled()`); LOANPILOT_LAYOUT_RESTRUCTURE=0 switches it off. A text PDF needs no OCR, so it works on the hosted
website too; only scans and photos still need the OCR engine, which the free Render plan cannot run.

`LABELS` lists the usual wordings of each detail in Indian sanction letters; the demo reader uses it to read a form or a table
(offline_reader.py), and `pair_labels` uses it to recognise a label.
"""

import math
import os
import re
from statistics import median


def enabled() -> bool:
    """ON unless LOANPILOT_LAYOUT_RESTRUCTURE=0 (D-072, switched on by D-084: with it off, a bank's own PDF was refused)."""
    return os.environ.get("LOANPILOT_LAYOUT_RESTRUCTURE", "").strip().lower() not in ("0", "false", "no", "off")


# the usual wordings of each detail's label (lower case); the longest are tried first
LABELS: dict[str, tuple[str, ...]] = {
    "amount": ("loan amount sanctioned", "sanctioned loan amount", "sanctioned amount", "amount sanctioned", "sanction amount", "loan amount",
               "amount of loan", "amount of the loan", "facility amount", "principal amount", "loan sanctioned", "sanctioned limit", "limit sanctioned"),
    "tenure": ("loan tenure", "repayment tenure", "repayment period", "tenure of loan", "tenure of the loan", "term of loan", "loan term",
               "period of loan", "loan period", "tenure", "tenor"),
    "moratorium": ("moratorium period", "moratorium", "emi holiday", "repayment holiday"),
    "rate_type": ("type of interest rate", "interest rate type", "type of rate of interest", "rate type", "type of rate", "interest type",
                  "nature of interest", "nature of rate"),
    "benchmark": ("reference benchmark", "benchmark rate", "external benchmark rate", "external benchmark", "benchmark", "linked benchmark"),
    "rate": ("rate of interest", "interest rate", "applicable rate of interest", "applicable interest rate", "applicable rate", "roi", "interest"),
    "reset": ("interest reset frequency", "reset frequency", "rate reset", "interest reset", "reset period", "reset"),
    "processing_fee": ("processing fees", "processing fee", "processing charges", "processing charge", "loan processing fee"),
    "part_prepayment_charge": ("part-prepayment charges", "part-prepayment charge", "part prepayment charges", "part prepayment charge",
                               "partial prepayment charges", "partial prepayment charge", "prepayment charges", "prepayment charge",
                               "part payment charges", "part-payment charges"),
    "foreclosure_charge": ("foreclosure charges", "foreclosure charge", "pre-closure charges", "pre-closure charge", "preclosure charges",
                           "preclosure charge", "foreclosure"),
    "lock_in": ("lock-in period", "lock in period", "lock-in", "lock in"),
    "sanction_date": ("date of sanction", "sanction date", "date of sanction letter", "sanctioned on"),
    "first_emi_date": ("first emi date", "date of first emi", "first emi due date", "first emi due on", "first emi due", "emi start date",
                       "first instalment date", "first installment date", "date of first instalment", "date of first installment"),
    "loan_type": ("type of loan", "loan type", "product", "loan product", "facility"),
    "purpose": ("purpose of loan", "purpose of the loan", "loan purpose", "purpose", "end use"),
    "lender": ("lender", "name of lender", "lender name", "bank name", "name of the bank", "issued by"),
}
_ALL = sorted({(lab, key) for key, labs in LABELS.items() for lab in labs}, key=lambda x: -len(x[0]))
_NUMBERING = r"(?:\(?[0-9ivx]{1,4}[.)]|[0-9]{1,2}(?=\s)|[a-z][.)]|[-•*·])?\s*"  # "3.", "(iv)", a bullet, or a table's bare row number
_NOTE = r"(?:\s*\([^()]{0,60}\))?"  # a note in brackets that belongs to the label: "(in Rupees)", "(year/months/days)"
_AFTER = _NOTE + r"(?:\s+and\s+type" + _NOTE + r")?"  # RBI's Key Facts Statement: "Interest rate (%) and type (fixed or floating or hybrid)"
_SEP = r"\s*[:\-–—|=]?\s*"


def label_of(line: str) -> tuple[str, str, str] | None:
    """(field, label as written, the rest of the line) if the line starts with a known label; None otherwise."""
    low = line.lower()
    for lab, key in _ALL:
        pat = re.escape(lab).replace(r"\ ", r"[ \t]*").replace(r"\-", r"[-‐ ]?").replace("emi", "em[il1|]")  # a scan reads EMI as EMl
        m = re.match(rf"^\s*{_NUMBERING}({pat})(?![a-z])" + _AFTER + _SEP, low)
        if m:
            return key, line[m.start(1):m.end(1)], line[m.end():].strip()
    return None


def _label_only(line: str) -> bool:
    """A line that is a label and nothing else ("Sanctioned Amount", "Tenure :")."""
    hit = label_of(line)
    return bool(hit) and not re.sub(r"[\s:\-–—|=.]", "", hit[2]) and len(line.split()) <= 7


_VALUE_HINT = re.compile(r"\d|%|₹|\b(?:rs|inr|fixed|floating|variable|nil|none|not applicable|n\.?a\.?|repo|mclr|rllr|eblr|ebllr|"
                         r"reference rate|monthly|quarterly|half[- ]yearly|yearly|annually|home|car|education|personal|business)\b", re.I)


def _value_like(line: str) -> bool:
    """A short line that reads as a value (a number, an amount, a date, a rate type, nil) and is not itself a label."""
    s = line.strip()
    return bool(s) and not _label_only(s) and len(s.split()) <= 14 and bool(_VALUE_HINT.search(s))


def pair_labels(text: str) -> str:
    """Join each label that stands alone on its line to its value: the next line ("Tenure" / "240 months"), or, for a run of k labels
    followed by k values (a table read column by column), the value in the same position. Every other line is kept as it is."""
    lines = text.split("\n")
    out: list[str] = []
    i = 0
    while i < len(lines):
        k = 0
        while i + k < len(lines) and _label_only(lines[i + k]):
            k += 1
        if k >= 2 and i + 2 * k <= len(lines) and all(_value_like(lines[i + k + j]) for j in range(k)):
            out += [f"{lines[i + j].strip()} {lines[i + k + j].strip()}" for j in range(k)]  # a column of labels, then their values
            i += 2 * k
            continue
        nxt = lines[i + 1].strip() if i + 1 < len(lines) else ""
        if k == 1 and nxt and (_value_like(nxt) or (len(nxt.split()) <= 8 and not nxt.endswith(":") and label_of(nxt) is None)):
            out.append(f"{lines[i].strip()} {nxt}")  # a label with its value under it ("Lender" / "Meridian Demo Bank")
            i += 2
            continue
        out.append(lines[i])
        i += 1
    return "\n".join(out)


# ---------------------------------------------------------------- a scan: rows from where each piece of text sits on the page
def _tilt(boxes) -> float:
    """The page's tilt (radians), from the top edges of the wider boxes; 0 when there is nothing to measure."""
    angles = []
    for pts, _ in boxes:
        (x0, y0), (x1, y1) = pts[0], pts[1]
        w, h = math.hypot(x1 - x0, y1 - y0), math.hypot(pts[3][0] - x0, pts[3][1] - y0)
        if w > 3 * max(h, 1):
            angles.append(math.atan2(y1 - y0, x1 - x0))
    return median(angles) if len(angles) >= 3 else 0.0


def rows_from_boxes(result, page_width: float | None = None) -> list[str]:
    """The OCR engine's boxes ([points, text, score], points clockwise from the top left) as lines in reading order.

    The page is straightened by its measured tilt; boxes whose middles lie within about half a line height of a row's middle join that
    row, left to right; and if the page has two columns of running text (most rows split by a wide gap at the same place, with several
    words on both sides), the left column is read first, then the right. A form or a table (a short label left, its value right) is
    kept row by row, label next to value."""
    boxes = [(b[0], str(b[1]).strip()) for b in (result or []) if str(b[1]).strip()]
    if not boxes:
        return []
    t = _tilt(boxes)
    c, s = math.cos(-t), math.sin(-t)
    items = []
    for pts, text in boxes:
        xs = [p[0] * c - p[1] * s for p in pts]
        ys = [p[0] * s + p[1] * c for p in pts]
        items.append({"x0": min(xs), "x1": max(xs), "y": (min(ys) + max(ys)) / 2, "h": max(ys) - min(ys), "text": text})
    h = median(i["h"] for i in items) or 1.0
    rows: list[dict] = []
    for it in sorted(items, key=lambda i: i["y"]):
        if rows and abs(rows[-1]["y"] - it["y"]) <= 0.55 * h:
            r = rows[-1]
            r["items"].append(it)
            r["y"] = sum(i["y"] for i in r["items"]) / len(r["items"])
        else:
            rows.append({"y": it["y"], "items": [it]})
    for r in rows:
        r["items"].sort(key=lambda i: i["x0"])
    width = page_width or (max(i["x1"] for i in items) - min(i["x0"] for i in items)) or 1.0
    split = _column_gap(rows, width)
    join = lambda its: " ".join(i["text"] for i in its)  # noqa: E731
    if split is None:
        return [join(r["items"]) for r in rows]
    left = [join([i for i in r["items"] if i["x1"] <= split]) for r in rows]
    right = [join([i for i in r["items"] if i["x1"] > split]) for r in rows]
    return [l for l in left if l] + [r for r in right if r]


def _column_gap(rows: list[dict], width: float) -> float | None:
    """Where two columns meet (an x position), or None: the same wide gap in most rows, with running text on its left (a narrow panel
    of key terms may sit on its right). A short label beside its value is a table row and stays together."""
    gaps = []
    for r in rows:
        its = r["items"]
        if len(its) < 2:
            continue
        g, k = max((its[j + 1]["x0"] - its[j]["x1"], j) for j in range(len(its) - 1))
        if g > 0.08 * width:
            left, right = " ".join(i["text"] for i in its[:k + 1]), " ".join(i["text"] for i in its[k + 1:])
            gaps.append(((its[k]["x1"] + its[k + 1]["x0"]) / 2, len(left.split()), len(right.split()), label_of(left) is not None))
    multi = [r for r in rows if len(r["items"]) >= 2]
    if len(gaps) < 4 or len(gaps) < 0.5 * max(1, len(multi)):
        return None
    mid = median(g[0] for g in gaps)
    same = [g for g in gaps if abs(g[0] - mid) < 0.06 * width]
    if len(same) < 0.7 * len(gaps):
        return None
    running = sum(1 for g in same if g[1] >= 5 and not g[3])  # running text on the left; the right may be a narrow panel of key terms
    return mid if running >= 0.6 * len(same) else None
