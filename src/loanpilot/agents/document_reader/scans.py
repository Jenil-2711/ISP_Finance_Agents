"""Scanned versions of the sample letters, made in code for the tests and the accuracy report (D-059); dataset v1.1 stays as it is.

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
