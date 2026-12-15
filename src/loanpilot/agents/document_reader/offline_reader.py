"""A scripted stand-in for the AI model: reads the specimen sanction letters with patterns.

It lets the whole Document Reader run offline and deterministically (tests, and the demo when no
live AI is connected). It sees only what the real model would see: the masked letter text.
It is NOT the AI: the screen says "demo reader" whenever this is in use.
"""

import re

from loanpilot.llm import LLMResponse, ToolCall, Usage

LT = {"Home Loan": "home", "Car Loan": "car", "Education Loan": "education", "Personal Loan": "personal", "Business Loan": "business"}
MONTHS = {m: i for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"], 1)}
BENCH = {"Repo Rate": "repo", "MCLR": "mclr", "Reference Rate": "lender_reference_rate"}


def iso(text: str) -> str:
    d, m, y = re.match(r"(\d+) (\w+) (\d{4})", text).groups()
    return f"{y}-{MONTHS[m]:02d}-{int(d):02d}"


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

    v, c = first(r"sanctions you an? (.+?)\.", text)
    add("loan_type", LT.get(v), c)
    v, c = first(r"Purpose of loan: (.+?)\.", text)
    add("purpose", "business" if v and "business purposes" in v else "personal", c)
    v, c = first(r"^Lender: (.+)$", text)
    add("lender", v, c)
    v, c = first(r"Date of sanction: (.+)$", text)
    add("sanction_date", iso(v) if v else None, c)
    v, c = first(r"First EMI is due on (.+?)\.", text)
    add("first_emi_date", iso(v) if v else None, c)
    v, c = first(r"Loan amount sanctioned: Rs\. ([\d,\.]+)", text)
    add("amount", v.replace(",", "") if v else None, c)
    v, c = first(r"Tenure: (\d+) months", text)
    add("tenure", v, c)
    v, c = first(r"Moratorium: (\d+) months", text)
    if v:
        add("moratorium", v, c)
    else:
        _, c = first(r"No moratorium applies[^\n]*", text)
        add("moratorium", "0" if c else None, c)
    fl = re.search(r"rate of interest is floating, linked to .+?: (Repo Rate|MCLR|Reference Rate) \+ ([\d\.]+)% per annum", text)
    fx = re.search(r"rate of interest is fixed at ([\d\.]+)% per annum", text)
    if fl:
        cite = fl.group(0)
        add("rate_type", "floating", cite)
        add("benchmark", BENCH[fl.group(1)], cite)
        add("rate", fl.group(2), cite)
        v, c = first(r"reset every (\d+) months", text)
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
    v, c = first(r"Processing fee: Rs\. ([\d,\.]+)", text)
    add("processing_fee", v.replace(",", "") if v else None, c)
    for key, word in (("part_prepayment_charge", "Part-prepayment"), ("foreclosure_charge", "Foreclosure")):
        v, c = first(rf"{word} charge: ([\d\.]+)%", text)
        if v:
            add(key, v, c)
        else:
            _, c = first(rf"No {word.lower()} charge applies\.", text)
            add(key, "0" if c else None, c, "found" if c else "missing")
    v, c = first(r"Lock-in period: (\d+) months", text)
    if v:
        add("lock_in", v, c)
    else:
        _, c = first(r"There is no lock-in period\.", text)
        add("lock_in", "0" if c else None, c, "found" if c else "missing")
    return out


def letter_model(drop=(), blur=()):
    """A FakeClient script item: answers with record_loan_details built from the letter in the user message."""

    def respond(system, messages, tools):
        user = messages[0]["content"]
        entries = read_letter(user, drop, blur)
        return LLMResponse(tool_calls=(ToolCall("t1", "record_loan_details", {"fields": entries}),), usage=Usage(500, 300), stop_reason="tool_use")

    return respond
