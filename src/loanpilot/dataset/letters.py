"""Dataset v1.1: sample sanction letters (text-based PDFs) for the loans that have a letter id.

One letter per loan, written from the loan's row in dataset v1 and nothing else. The letters give
each of the 16 loan details in the sentences a lender would use. Borrowers get a made-up name, PAN
and account number (marked SPECIMEN) so the personal-data masking has something real to hide.
No file in dataset v1 is changed. Run: python -m loanpilot.dataset.letters
"""

import hashlib
from datetime import date
from decimal import Decimal
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from .io import DATA_V1, REPO_ROOT, read_csv

DATA_V1_1 = REPO_ROOT / "data" / "v1.1"
LETTERS = DATA_V1_1 / "letters"

FIRST = ["Asha", "Ravi", "Meera", "Kabir", "Nisha", "Arjun", "Divya", "Rohan", "Isha", "Vikram"]
LAST = ["Rao", "Kumar", "Shah", "Iyer", "Nair", "Mehta", "Gupta", "Patel", "Singh", "Joshi"]
LOAN_NAME = {"home": "Home Loan", "car": "Car Loan", "education": "Education Loan", "personal": "Personal Loan", "business": "Business Loan"}
PURPOSE = {"personal": "for your personal use, not for business", "business": "for the business purposes of your enterprise"}
BENCH = {"repo": "the RBI Repo Rate", "mclr": "the Lender's MCLR", "lender_reference_rate": "the Lender's Reference Rate"}
BENCH_SHORT = {"repo": "Repo Rate", "mclr": "MCLR", "lender_reference_rate": "Reference Rate"}


def indian(amount: Decimal) -> str:
    """5500000 -> 55,00,000 (lakh and crore grouping); paise only when present."""
    n = int(amount)
    s = str(n)
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        s = ",".join(groups + [tail])
    paise = amount - n
    return f"{s}.{int(paise * 100):02d}" if paise else s


def pct(v: str) -> str:
    return f"{Decimal(v):.2f}"


def long_date(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%B %Y')}"


def person(borrower_id: str) -> tuple[str, str, str]:
    n = int(borrower_id[1:])
    name = f"{FIRST[n % 10]} {LAST[(n // 10 + n) % 10]}"
    pan = "".join(chr(65 + (n * k) % 26) for k in (3, 5, 7, 11, 13)) + f"{n % 10000:04d}" + chr(65 + n % 26)
    account = f"{(n * 7919) % 10**12:012d}"
    return name, pan, account


def letter_lines(loan: dict, lender_name: str) -> list[str]:
    name, pan, account = person(loan["borrower_id"])
    floating = loan["rate_type"] == "floating"
    L = [
        "SANCTION LETTER (SPECIMEN: all details are made up)",
        f"Reference: {loan['sanction_letter_id']}",
        f"Date of sanction: {long_date(loan['sanction_date'])}",
        "",
        f"Borrower: {name}",
        f"PAN: {pan}",
        f"Loan account number: {account}",
        "",
        f"Dear {name},",
        "",
        f"{lender_name} sanctions you a {LOAN_NAME[loan['loan_type']]}.",
        f"Purpose of loan: {PURPOSE[loan['purpose']]}.",
        f"Lender: {lender_name}",
        f"Loan amount sanctioned: Rs. {indian(Decimal(loan['sanctioned_amount_inr']))}",
        f"Tenure: {loan['original_tenure_months']} months",
        f"First EMI is due on {long_date(loan['first_emi_date'])}.",
    ]
    mor = loan["moratorium_months"]
    L.append(f"Moratorium: {mor} months. Interest during the moratorium is added to the loan." if mor else "No moratorium applies to this loan.")
    if floating:
        b = loan["benchmark_type"]
        L.append(f"The rate of interest is floating, linked to {BENCH[b]}: {BENCH_SHORT[b]} + {pct(loan['spread_pct'])}% per annum.")
        L.append(f"The rate is reset every {loan['reset_frequency_months']} months.")
    else:
        L.append(f"The rate of interest is fixed at {pct(loan['fixed_rate_pct'])}% per annum for the whole tenure.")
    L.append(f"Processing fee: Rs. {indian(Decimal(loan['processing_fee_paid_inr']))} (plus GST)")
    pp, fc, lock = Decimal(loan["part_prepayment_charge_pct"]), Decimal(loan["foreclosure_charge_pct"]), int(loan["lock_in_months"])
    L.append(f"Part-prepayment charge: {pp:.2f}% of the amount prepaid." if pp else "No part-prepayment charge applies.")
    L.append(f"Foreclosure charge: {fc:.2f}% of the outstanding amount." if fc else "No foreclosure charge applies.")
    L.append(f"Lock-in period: {lock} months." if lock else "There is no lock-in period.")
    L += ["", "Please sign and return a copy of this letter to accept the terms above.", f"For {lender_name}", "Authorised signatory"]
    return L


def write_pdf(path: Path, lines: list[str]) -> None:
    c = canvas.Canvas(str(path), pagesize=A4, invariant=1, pageCompression=0)  # invariant: same bytes every run
    c.setTitle("Sanction letter (specimen)")
    y = 800
    for line in lines:
        c.setFont("Helvetica-Bold" if line.startswith("SANCTION LETTER") else "Helvetica", 11)
        c.drawString(56, y, line)
        y -= 18
    c.showPage()
    c.save()


def generate(out: Path = LETTERS, source: Path = DATA_V1) -> list[Path]:
    lenders = {l["lender_id"]: l["lender_name"] for l in read_csv(source / "lenders.csv")}
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for loan in sorted(read_csv(source / "loans.csv"), key=lambda r: r["sanction_letter_id"]):
        if not loan["sanction_letter_id"]:
            continue
        p = out / f"{loan['sanction_letter_id']}.pdf"
        write_pdf(p, letter_lines(loan, lenders[loan["lender_id"]]))
        paths.append(p)
    return paths


def checksums(paths: list[Path]) -> str:
    return "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  letters/{p.name}\n" for p in sorted(paths))


def main() -> None:
    paths = generate()
    (DATA_V1_1 / "SHA256SUMS").write_text(checksums(paths), encoding="utf-8")
    print(f"wrote {len(paths)} letters to {LETTERS}")


if __name__ == "__main__":
    main()
