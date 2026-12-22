"""Scanned versions of the sample letters, made in code for the tests and the accuracy report (D-060); dataset v1.1 stays as it is.

Each letter's own text is drawn on an A4 page at 300 dots per inch in 12-point type, then made to look scanned: tilted, blurred,
speckled and saved as a JPEG. Two qualities: "clean" (a flat office scan) and "rough" (a tilted, blurry, speckled phone photo).
A fixed seed makes every picture the same every time.
"""

import io
import random

PROFILES = {  # font size (px), blur radius, speckles, tilt (degrees), JPEG quality
    "clean": (50, 0.6, 5_000, 0.8, 80),
    "rough": (40, 1.0, 20_000, 1.5, 70),
}
WIDTH = 2480  # A4 at 300 dots per inch


def letter_image(text: str, quality: str = "clean", seed: int = 1) -> bytes:
    """A JPEG of the letter's text, scanned at the given quality."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont

    size, blur, speckles, tilt, jpeg = PROFILES[quality]
    font = ImageFont.load_default(size=size)
    measure = ImageDraw.Draw(Image.new("L", (1, 1)))
    lines = []
    for para in text.splitlines():
        cur = ""
        for word in para.split(" "):
            trial = (cur + " " + word).strip()
            if cur and measure.textlength(trial, font=font) > WIDTH - 300:
                lines.append(cur)
                cur = word
            else:
                cur = trial
        lines.append(cur)
    step = int(size * 1.5)
    img = Image.new("L", (WIDTH, 200 + step * len(lines)), 255)
    draw = ImageDraw.Draw(img)
    for i, line in enumerate(lines):
        draw.text((150, 100 + step * i), line, fill=20, font=font)
    img = img.rotate(tilt, expand=True, fillcolor=255, resample=Image.BICUBIC).filter(ImageFilter.GaussianBlur(blur))
    rng, px = random.Random(seed), img.load()
    for _ in range(speckles):
        px[rng.randrange(img.width), rng.randrange(img.height)] = rng.choice((0, 255))
    out = io.BytesIO()
    img.save(out, "JPEG", quality=jpeg)
    return out.getvalue()


def split_pages(image: bytes, pages: int = 2) -> list[bytes]:
    """The same picture cut into pages, top to bottom, each cut in the white gap between two lines of text, as a person photographs
    whole pages (a letter photographed as several pages)."""
    from PIL import Image

    img = Image.open(io.BytesIO(image)).convert("L")
    w, h = img.size
    ink = [sum(1 for x in range(0, w, 4) if img.getpixel((x, y)) < 128) for y in range(h)]
    cuts = [0]
    for n in range(1, pages):
        near = h * n // pages
        window = range(max(cuts[-1] + 1, near - h // 6), min(h - 1, near + h // 6))
        cuts.append(min(window, key=lambda y: (ink[y], abs(y - near))))  # the emptiest row near the planned cut
    cuts.append(h)
    out = []
    for top, bottom in zip(cuts, cuts[1:]):
        buf = io.BytesIO()
        img.crop((0, top, w, bottom)).save(buf, "JPEG", quality=85)
        out.append(buf.getvalue())
    return out


def scanned_pdf(images: list[bytes]) -> bytes:
    """A PDF with one picture per page and no text layer: what a scanner produces."""
    from PIL import Image
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas

    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    for data in images:
        img = Image.open(io.BytesIO(data))
        w, h = 595, 595 * img.height / img.width
        c.setPageSize((w, h))
        c.drawImage(ImageReader(io.BytesIO(data)), 0, 0, w, h)
        c.showPage()
    c.save()
    return buf.getvalue()


# ---------------------------------------------------------------- letters laid out unlike the sample letters (D-072)
FORM_HEADER = ["MERIDIAN DEMO BANK", "Retail Assets Division, Ahmedabad Regional Office", "HOME LOAN SANCTION LETTER",
               "Fictional sample for testing. Not issued by a real lender."]
FORM_BODY = ("We are pleased to inform you that your application for a home loan has been approved on the terms below. "
             "The loan is subject to the general terms and conditions of the bank and to the execution of the loan documents. "
             "Please read the key terms carefully and contact your branch if anything is not clear to you.")
FORM_ROWS = [("Lender", "Meridian Demo Bank"), ("Type of Loan", "Home Loan"), ("Purpose", "Purchase of residential flat"),
             ("Date of Sanction", "19/11/2026"), ("Sanctioned Amount", "Rs. 45,00,000"), ("Repayment Period", "240 months"),
             ("Moratorium", "Nil"), ("ROI", "Repo Rate + 2.75% (Floating)"), ("Reset Frequency", "Quarterly"),
             ("First EMI Date", "05-Jan-2027"), ("Processing Charges", "Rs. 11,800"), ("Part Prepayment Charges", "Nil"),
             ("Foreclosure Charges", "Nil"), ("Lock-in Period", "Nil")]
FORM_EXPECTED = {"lender": "Meridian Demo Bank", "loan_type": "home", "purpose": "personal", "sanction_date": "2026-11-19", "amount": "4500000",
                 "tenure": "240", "moratorium": "0", "rate_type": "floating", "benchmark": "repo", "rate": "2.75", "reset": "3",
                 "first_emi_date": "2027-01-05", "processing_fee": "11800", "part_prepayment_charge": "0", "foreclosure_charge": "0", "lock_in": "0"}


def form_image(layout: str = "table", seed: int = 1) -> bytes:
    """A JPEG of a sanction letter laid out as a form, unlike the sample letters:
    table (labels left, values far right, in a larger type), stacked (each label above its value), columns (running text on the left,
    the key terms on the right, stacked), tilted (the table photographed 3 degrees off)."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont

    small, big = ImageFont.load_default(size=44), ImageFont.load_default(size=54)
    img = Image.new("L", (WIDTH, 3508), 255)
    d = ImageDraw.Draw(img)
    y = 120
    for i, h in enumerate(FORM_HEADER):
        d.text((150, y), h, fill=20, font=big if i in (0, 2) else small)
        y += 90
    y += 40
    if layout in ("table", "tilted"):
        for label, value in FORM_ROWS:
            d.line((140, y - 18, WIDTH - 140, y - 18), fill=150, width=2)
            d.text((170, y + 6), label, fill=20, font=small)  # the label a little lower and smaller than its value
            d.text((1250, y), value, fill=20, font=big)
            y += 120
    elif layout == "stacked":
        for label, value in FORM_ROWS:
            d.text((150, y), label, fill=20, font=small)
            d.text((230, y + 62), value, fill=20, font=big)
            y += 170
    elif layout == "columns":
        words, lines, cur = FORM_BODY.split(" "), [], ""
        for w in words:  # the left column: running text, about 1,050 pixels wide
            if cur and d.textlength(cur + " " + w, font=small) > 1050:
                lines.append(cur); cur = w
            else:
                cur = (cur + " " + w).strip()
        lines.append(cur)
        top = y
        for line in lines:
            d.text((150, y), line, fill=20, font=small)
            y += 70
        y = top
        for label, value in FORM_ROWS:  # the right column: the key terms, each label above its value
            d.text((1400, y), label, fill=20, font=small)
            d.text((1440, y + 56), value, fill=20, font=small)
            y += 132
    else:
        raise ValueError(f"unknown layout {layout}")
    if layout == "tilted":
        img = img.rotate(3, expand=True, fillcolor=255, resample=Image.BICUBIC)
    img = img.filter(ImageFilter.GaussianBlur(0.6))
    rng, px = random.Random(seed), img.load()
    for _ in range(4000):
        px[rng.randrange(img.width), rng.randrange(img.height)] = rng.choice((0, 255))
    out = io.BytesIO()
    img.save(out, "JPEG", quality=82)
    return out.getvalue()
