"""A scripted stand-in for the AI model: reads the specimen sanction letters with patterns.

It lets the whole Document Reader run offline and deterministically (tests, and the demo when no
live AI is connected). It sees only what the real model would see: the masked letter text.
It is NOT the AI: the screen says "demo reader" whenever this is in use.
Its patterns allow a missing space and a missing full stop, so it also reads the text of a scanned letter (OCR glues words: D-060);
on a text-based PDF it reads exactly what it read before.
A letter laid out as a form or a table ("Sanctioned Amount  Rs. 45,00,000", "ROI: Repo Rate + 2.75% (Floating)") is read by `read_form`,
with the usual wordings of each label (restructure.LABELS, D-072), for every detail the sample-letter patterns did not find.
"""

import re

from loanpilot.llm import LLMResponse, ToolCall, Usage

from .restructure import enabled as restructure_on, label_of

LT = {"Home Loan": "home", "Car Loan": "car", "Education Loan": "education", "Personal Loan": "personal", "Business Loan": "business"}
MONTHS = {m: i for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"], 1)}
BENCH = {"Repo Rate": "repo", "MCLR": "mclr", "Reference Rate": "lender_reference_rate"}


def iso(text: str) -> str | None:
    m = re.match(r"(\d{1,2})\s*([A-Za-z]+)\s*(\d{4})", text.strip())
    if not m or m.group(2).capitalize() not in MONTHS:
        return None  # a date the scan garbled is reported as missing, never guessed
    d, mo, y = m.groups()
    return f"{y}-{MONTHS[mo.capitalize()]:02d}-{int(d):02d}"


def first(pattern: str, text: str):
    m = re.search(pattern, text, re.M)
    if not m:
        return None, None
    return (m.group(1) if m.groups() else m.group(0)), m.group(0).strip()


def read_letter(text: str, drop=(), blur=()) -> list[dict]:
    """Entries as the model would report them. `drop`: fields the letter should not state; `blur`: fields to report as uncertain."""
    out = []

    def add(name, value, cite, status="found", reason=""):
        if name in drop:
            out.append({"name": name, "status": "missing"})
            return
        if name in blur:
            status, reason = "uncertain", "the wording is ambiguous"
        e = {"name": name, "status": status, "citation": cite or ""}
        if value is not None:
            e["value"] = str(value)
        if reason:
            e["reason"] = reason
        out.append(e)

    v, c = first(r"sanctions\s*you\s*an?\W?\s*(.+?\s*Loan)\b", text)
    add("loan_type", LT.get(re.sub(r"(?<=[a-z])(?=Loan)", " ", v or "")), c)
    v, c = first(r"Purpose\s*of\s*loan\s*:\s*(.+?)(?:\.|$)", text)
    add("purpose", "business" if v and re.search(r"business\s*purposes", v) else "personal", c)
    v, c = first(r"^Lender(?:\s*[:;.,]\s*|\s+)(.+)$", text)
    add("lender", v.strip().rstrip(".,;:'") if v else None, c)  # a stray mark a scan added after the name is not part of it
    v, c = first(r"Date\s*of\s*sanction\s*:\s*(.+)$", text)
    add("sanction_date", iso(v) if v else None, c)
    v, c = first(r"First\s*EM[Il1]\s*is\s*due\s*o?n\s*:?\s*(.+?)(?:\.|$)", text)
    add("first_emi_date", iso(v) if v else None, c)
    v, c = first(r"Loan\s*amount\s*sanctioned\s*:\s*Rs\.?\s*([\d,\.]+)", text)
    add("amount", v.replace(",", "").rstrip(".") if v else None, c)
    v, c = first(r"Tenure\s*:\s*(\d+)\s*months", text)
    add("tenure", v, c)
    v, c = first(r"Moratorium\s*:\s*(\d+)\s*months", text)
    if v:
        add("moratorium", v, c)
    else:
        _, c = first(r"No\s*moratorium\s*applies[^\n]*", text)
        add("moratorium", "0" if c else None, c)
    fl = re.search(r"rate\s*of\s*interest\s*is\s*floating,\s*linked\s*to\s*.+?:\s*(Repo\s*Rate|MCLR|Reference\s*Rate)\s*\+\s*([\d\.]+)%\s*per\s*annum", text)
    fx = re.search(r"rate\s*of\s*interest\s*is\s*fixed\s*at\s*([\d\.]+)%\s*per\s*annum", text)
    if fl:
        cite = fl.group(0)
        add("rate_type", "floating", cite)
        add("benchmark", BENCH.get(re.sub(r"(?<=[a-z])(?=Rate)|\s+", " ", fl.group(1)).strip()), cite)
        add("rate", fl.group(2), cite)
        v, c = first(r"reset\s*every\s*(\d+)\s*months", text)
        add("reset", v, c)
    elif fx:
        cite = fx.group(0)
        add("rate_type", "fixed", cite)
        add("benchmark", "none", cite)
        add("rate", fx.group(1), cite)
        add("reset", "none", cite)
    else:
        for k in ("rate_type", "benchmark", "rate", "reset"):
            add(k, None, "", "missing")
    v, c = first(r"Processing\s*fee\s*:\s*Rs\.?\s*([\d,\.]+)", text)
    add("processing_fee", v.replace(",", "").rstrip(".") if v else None, c)
    for key, word in (("part_prepayment_charge", "Part-prepayment"), ("foreclosure_charge", "Foreclosure")):
        v, c = first(rf"{word}\s*charge\s*:\s*([\d\.]+)%", text)
        if v:
            add(key, v, c)
        else:
            _, c = first(rf"No\s*{word.lower()}\s*charge\s*applies\.?", text)
            add(key, "0" if c else None, c, "found" if c else "missing")
    v, c = first(r"Lock-in\W{0,2}period\s*:\s*(\d+)\s*months", text)
    if v:
        add("lock_in", v, c)
    else:
        _, c = first(r"There\s*is\s*no\s*lock-in\W{0,2}period\.?", text)
        add("lock_in", "0" if c else None, c, "found" if c else "missing")
    form = read_form(text) if restructure_on() else {}
    for i, e in enumerate(out):  # a detail the sample-letter patterns missed, read from a form or a table line
        if e["name"] in form and (e["status"] == "missing" or not e.get("value") or not e.get("citation")) and e["name"] not in drop:
            value, cite, status, reason = form[e["name"]]
            if e["name"] in blur:
                status, reason = "uncertain", "the wording is ambiguous"
            out[i] = {"name": e["name"], "status": status, "citation": cite, "value": value, **({"reason": reason} if reason else {})}
    return out


_MONEY = re.compile(r"(?:rs\.?|inr|₹)\s*([\d]{1,3}(?:,\d{2,3})+(?:\.\d+)?|\d+(?:\.\d+)?)|\b(\d{1,3}(?:,\d{2,3})+(?:\.\d{1,2})?)\b", re.I)
_PCT = re.compile(r"(\d+(?:\.\d+)?)\s*%")
_MONTHS_N = re.compile(r"(\d+)\s*(?:months?|mths?)\b", re.I)
_NIL = re.compile(r"\b(nil|none|no|not applicable|n\.a\.?|zero|waived)\b", re.I)
_BENCH = [(r"\bmclr\b", "mclr"), (r"\b(?:repo(?:\s*rate)?|rllr|ebllr|eblr|external\s*benchmark(?:\s*(?:lending\s*)?rate)?)\b", "repo"),
          (r"\breference\s*rate\b|\bplr\b|\bbplr\b", "lender_reference_rate")]
_RESET_WORDS = {"monthly": "1", "quarterly": "3", "half-yearly": "6", "half yearly": "6", "semi-annual": "6", "annually": "12", "annual": "12", "yearly": "12"}
_BOTH_CHARGES = re.compile(r"(?i)^\W*(?:\d{1,2}[.)]?\s+)?(?:part[\s-]*)?pre[\s-]*payment\s*(?:charges?\s*)?(?:/|&|and)\s*(?:fore|pre)[\s-]*closure\s*charges?\b(.*)$")
_TYPES = ("home", "car", "education", "personal", "business")


def _bench(text: str):
    low = text.lower()
    return next(((m.start(), name) for pat, name in _BENCH for m in [re.search(pat, low)] if m), None)


def read_form(text: str) -> dict:
    """Details read from label-and-value lines, in any order and wording: {field: (value, the line as cited, status, reason)}.
    Only what a line plainly states; a value in other units (years, lakhs) is left for the person, never converted."""
    from .reader import dates_in

    got: dict = {}

    def put(key, value, cite, status="found", reason=""):
        if key not in got and value not in (None, ""):
            got[key] = (str(value), cite, status, reason)

    for raw in text.split("\n"):
        line = raw.strip()
        both = _BOTH_CHARGES.match(line)  # one line for two charges: "Pre-payment / Foreclosure charges: Nil"
        if both:
            m = _PCT.search(both.group(1))
            value = m.group(1) if m else "0" if _NIL.search(both.group(1)) else None
            put("part_prepayment_charge", value, line)
            put("foreclosure_charge", value, line)
            continue
        hit = label_of(line)
        if not hit:
            continue
        key, _, rest = hit
        low = rest.lower()
        if key in ("amount", "processing_fee"):
            m = _MONEY.search(rest)
            if m and not (key == "processing_fee" and _PCT.search(rest) and not re.search(r"rs|inr|₹", low)):
                put(key, (m.group(1) or m.group(2)).replace(",", "").rstrip("."), line)
            elif key == "processing_fee" and _NIL.search(rest):
                put(key, "0", line)
        elif key in ("tenure", "moratorium", "lock_in"):
            m = _MONTHS_N.search(rest)
            if m:
                put(key, m.group(1), line)
            elif key != "tenure" and _NIL.search(rest):
                put(key, "0", line)
        elif key in ("part_prepayment_charge", "foreclosure_charge"):
            m = _PCT.search(rest)
            if m:
                put(key, m.group(1), line)
            elif _NIL.search(rest):
                put(key, "0", line)
        elif key in ("rate", "rate_type", "benchmark"):
            b = _bench(rest)
            spread = re.search(r"(?:\+\s*(?:spread\s*(?:of\s*)?)?|\bspread\s*(?:of\s*|[:=]\s*)?)(\d+(?:\.\d+)?)\s*%", rest, re.I)
            if re.search(r"\bfixed\b", low) and re.search(r"\b(floating|variable)\b", low):
                continue  # "fixed for 3 years, then floating": not one plain answer, so the person says which
            if key == "rate" and b and spread:
                put("rate_type", "floating", line); put("benchmark", b[1], line); put("rate", spread.group(1), line)
            elif key == "rate" and "fixed" in low and _PCT.search(rest):
                put("rate_type", "fixed", line); put("benchmark", "none", line); put("rate", _PCT.search(rest).group(1), line); put("reset", "none", line)
            elif key == "rate_type" and re.search(r"\b(floating|variable)\b", low):
                put("rate_type", "floating", line)
            elif key == "rate_type" and "fixed" in low:
                put("rate_type", "fixed", line)
            elif key == "rate" and re.search(r"\b(floating|variable)\b", low):  # "8.75% floating": the whole rate, so the spread is left for the person
                put("rate_type", "floating", line)
            elif key == "benchmark" and b:
                put("benchmark", b[1], line)
                if spread:
                    put("rate", spread.group(1), line)
                m = re.search(r"\breset\s+every\s+(\d+)\s*months?", low)
                if m:
                    put("reset", m.group(1), line)
        elif key == "reset":
            m = _MONTHS_N.search(rest)
            word = next((w for w in _RESET_WORDS if w in low), None)
            if m:
                put(key, m.group(1), line)
            elif word:
                put(key, _RESET_WORDS[word], line)
        elif key in ("sanction_date", "first_emi_date"):
            ds = sorted(dates_in(rest))
            if len(ds) == 1:
                y, mo, d = ds[0]
                put(key, f"{y}-{mo:02d}-{d:02d}", line)
        elif key == "loan_type":
            t = next((t for t in _TYPES if re.search(rf"\b{t}\b", low)), None)
            put(key, t, line)
        elif key == "purpose":
            put(key, "business" if "business" in low else "personal", line)
        elif key == "lender" and rest:
            put(key, rest.rstrip(".,;:"), line)
    if "loan_type" not in got:  # a title such as "HOME LOAN SANCTION LETTER"
        for raw in text.split("\n"):
            m = re.search(rf"\b({'|'.join(_TYPES)})\s+loan\b", raw, re.I)
            if m:
                put("loan_type", m.group(1).lower(), raw.strip())
                break
    if got.get("rate_type", ("",))[0] == "fixed":
        put("benchmark", "none", got["rate_type"][1]); put("reset", "none", got["rate_type"][1])
    return got


def letter_model(drop=(), blur=()):
    """A FakeClient script item: answers with record_loan_details built from the letter in the user message."""

    def respond(system, messages, tools):
        user = messages[0]["content"]
        entries = read_letter(user, drop, blur)
        return LLMResponse(tool_calls=(ToolCall("t1", "record_loan_details", {"fields": entries}),), usage=Usage(500, 300), stop_reason="tool_use")

    return respond
