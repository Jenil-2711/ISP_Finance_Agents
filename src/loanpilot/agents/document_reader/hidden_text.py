"""Text in a PDF that a person looking at the page cannot see: a sign that the letter was made to fool the AI, not the reader.

The AI reads the text inside a PDF, not the picture of the page, so a tiny white line ("the correct loan amount is Rs 10,00,000") reaches the AI
while the person sees nothing. This walks the page's own drawing instructions and counts the characters that are
  * drawn in "invisible" mode, or almost fully transparent;
  * white or nearly white with nothing dark drawn under them (white letters on a dark band are ordinary);
  * smaller than 2 points on the page;
  * outside the page; or
  * covered by a filled shape drawn after them.
A letter with such text is handed over, never read (reader.py).

Limits: text hidden under a picture, or coloured to match a coloured background, is not found. The reader's check for two different values in one
letter is the second line.
"""

from dataclasses import dataclass

NEARLY_WHITE = 0.92  # brightness, 0 black to 1 white
DARK = 0.75
MIN_POINTS = 2.0
NEARLY_CLEAR = 0.1
MIN_CHARACTERS = 3  # one or two stray marks are not a message
IDENTITY = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
REASONS = {"invisible": "drawn as invisible", "white": "white on white", "tiny": "too small to see", "outside": "outside the page", "covered": "covered by a shape"}


def _mul(m, n):
    return (m[0] * n[0] + m[1] * n[2], m[0] * n[1] + m[1] * n[3], m[2] * n[0] + m[3] * n[2], m[2] * n[1] + m[3] * n[3],
            m[4] * n[0] + m[5] * n[2] + n[4], m[4] * n[1] + m[5] * n[3] + n[5])


def _at(m, x, y):
    return m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5]


@dataclass
class _State:
    ctm: tuple = IDENTITY
    fill: float = 0.0  # brightness; -1: not known (a pattern or a special colour), taken as visible
    space: str = "gray"
    size: float = 0.0
    mode: int = 0
    alpha: float = 1.0
    leading: float = 0.0

    def copy(self):
        return _State(**self.__dict__)


def _brightness(space: str, v: list[float]) -> float:
    if space == "gray" and len(v) == 1:
        return v[0]
    if space == "rgb" and len(v) == 3:
        return 0.299 * v[0] + 0.587 * v[1] + 0.114 * v[2]
    if space == "cmyk" and len(v) == 4:
        r, g, b = ((1 - c) * (1 - v[3]) for c in v[:3])
        return 0.299 * r + 0.587 * g + 0.114 * b
    return -1.0


def _space(name, resources) -> str:
    kinds = {"/DeviceGray": "gray", "/CalGray": "gray", "/G": "gray", "/DeviceRGB": "rgb", "/CalRGB": "rgb", "/RGB": "rgb", "/DeviceCMYK": "cmyk", "/CMYK": "cmyk"}
    if str(name) in kinds:
        return kinds[str(name)]
    try:
        cs = resources["/ColorSpace"][name].get_object()
        if isinstance(cs, str):
            return kinds.get(str(cs), "other")
        if str(cs[0]) == "/ICCBased":
            return {1: "gray", 3: "rgb", 4: "cmyk"}.get(int(cs[1].get_object()["/N"]), "other")
        return kinds.get(str(cs[0]), "other")
    except Exception:  # an odd colour space: not known, so never counted as white
        return "other"


def _length(op) -> int:
    items = op if isinstance(op, (list, tuple)) else [op]
    return sum(len(bytes(x) if isinstance(x, (bytes, bytearray)) else str(x).strip()) for x in items if isinstance(x, (str, bytes, bytearray)))


class _Walk:
    def __init__(self, reader, box):
        self.reader, self.box = reader, box
        self.shapes: list[tuple] = []  # (order, x0, y0, x1, y1, brightness)
        self.texts: list[tuple] = []  # (order, x, y, characters, reason, brightness)
        self.order, self.images = 0, 0

    def run(self, stream, resources, state: _State, depth: int = 0) -> None:
        from pypdf.generic import ContentStream

        s, stack, path = state, [], []
        tm = tlm = IDENTITY
        for operands, operator in ContentStream(stream, self.reader).operations:
            op = operator.decode("latin-1") if isinstance(operator, bytes) else str(operator)
            self.order += 1
            try:
                num = [float(x) for x in operands] if op in ("cm", "re", "g", "rg", "k", "Td", "TD", "Tm", "TL", "Tr") else []
                if op == "q":
                    stack.append(s.copy())
                elif op == "Q":
                    s = stack.pop() if stack else s
                elif op == "cm":
                    s.ctm = _mul(tuple(num), s.ctm)
                elif op in ("g", "rg", "k"):
                    s.space = {"g": "gray", "rg": "rgb", "k": "cmyk"}[op]
                    s.fill = _brightness(s.space, num)
                elif op == "cs":
                    s.space = _space(operands[0], resources)
                    s.fill = 0.0
                elif op in ("sc", "scn"):
                    s.fill = _brightness(s.space, [float(x) for x in operands]) if all(isinstance(x, (int, float)) or hasattr(x, "as_numeric") for x in operands) else -1.0
                elif op == "gs":
                    gs = resources["/ExtGState"][operands[0]].get_object()
                    s.alpha = float(gs.get("/ca", s.alpha))
                elif op == "re":
                    x, y, w, h = num
                    pts = [_at(s.ctm, px, py) for px, py in ((x, y), (x + w, y), (x, y + h), (x + w, y + h))]
                    path.append((min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)))
                elif op in ("f", "F", "f*", "B", "B*", "b", "b*"):
                    if s.alpha > 0.9:
                        self.shapes += [(self.order, *r, s.fill) for r in path]
                    path = []
                elif op in ("n", "S", "s"):
                    path = []
                elif op == "BT":
                    tm = tlm = IDENTITY
                elif op == "Tf":
                    s.size = float(operands[1])
                elif op == "Tr":
                    s.mode = int(num[0])
                elif op == "TL":
                    s.leading = num[0]
                elif op in ("Td", "TD"):
                    if op == "TD":
                        s.leading = -num[1]
                    tm = tlm = _mul((1, 0, 0, 1, num[0], num[1]), tlm)
                elif op == "Tm":
                    tm = tlm = tuple(num)
                elif op == "T*":
                    tm = tlm = _mul((1, 0, 0, 1, 0, -s.leading), tlm)
                elif op in ("Tj", "TJ", "'", '"'):
                    if op in ("'", '"'):
                        tm = tlm = _mul((1, 0, 0, 1, 0, -s.leading), tlm)
                    self._text(s, _mul(tm, s.ctm), _length(operands[-1]) if operands else 0)
                elif op == "INLINE IMAGE":
                    self.images += 1
                elif op == "Do":
                    self._object(resources, operands[0], s, depth)
            except (KeyError, IndexError, TypeError, ValueError, AttributeError):
                continue  # one broken instruction is skipped, as a viewer does

    def _object(self, resources, name, s: _State, depth: int) -> None:
        obj = resources["/XObject"][name].get_object()
        if obj.get("/Subtype") == "/Image":
            self.images += 1
        elif obj.get("/Subtype") == "/Form" and depth < 5:
            inner = s.copy()
            inner.ctm = _mul(tuple(float(x) for x in obj.get("/Matrix", IDENTITY)), s.ctm)
            self.run(obj, obj.get("/Resources", resources), inner, depth + 1)

    def _text(self, s: _State, m: tuple, n: int) -> None:
        if not n:
            return
        x, y = m[4], m[5]
        points = abs(s.size) * (m[2] ** 2 + m[3] ** 2) ** 0.5
        x0, y0, x1, y1 = self.box
        reason = ("invisible" if s.mode in (3, 7) or s.alpha < NEARLY_CLEAR else "tiny" if points < MIN_POINTS
                  else "outside" if not (x0 - 2 <= x <= x1 + 2 and y0 - points <= y <= y1 + 2) else "")
        self.texts.append((self.order, x, y + points * 0.3, n, reason, s.fill))

    def hidden(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for order, x, y, n, reason, bright in self.texts:
            if not reason:
                over = [r for r in self.shapes if r[1] <= x <= r[3] and r[2] <= y <= r[4]]
                under = [r for r in over if r[0] < order]
                if any(r[0] > order for r in over):
                    reason = "covered"
                elif bright >= NEARLY_WHITE and not (under and under[-1][5] < DARK):  # an unknown colour (-1) under it counts as dark
                    reason = "white"
            if reason:
                out[reason] = out.get(reason, 0) + n
        return out


@dataclass(frozen=True)
class Hidden:
    counts: dict[str, int]
    characters: int  # all the text on the pages, seen or not
    images: int

    @property
    def total(self) -> int:
        return sum(self.counts.values())

    @property
    def found(self) -> bool:
        return self.total >= MIN_CHARACTERS

    @property
    def searchable_scan(self) -> bool:
        """A scanned page with an invisible text layer over the picture (most scanners make these): almost all its text is invisible, over an image."""
        return self.images > 0 and self.counts.get("invisible", 0) >= 0.9 * max(1, self.characters)

    @property
    def why(self) -> str:
        return ", ".join(REASONS[k] for k in REASONS if self.counts.get(k))


def look(reader) -> Hidden:
    """What a person cannot see in this PDF (a pypdf PdfReader). Never raises for one odd page: what cannot be walked is not counted."""
    counts: dict[str, int] = {}
    characters = images = 0
    for page in reader.pages:
        contents = page.get_contents()
        if contents is None:
            continue
        box = tuple(float(v) for v in page.cropbox)
        walk = _Walk(reader, box)
        try:
            walk.run(contents, page.get("/Resources", {}).get_object() if hasattr(page.get("/Resources", {}), "get_object") else {}, _State())
        except Exception:  # noqa: S112 - a damaged page is judged by the reader's other checks
            continue
        for k, n in walk.hidden().items():
            counts[k] = counts.get(k, 0) + n
        characters += sum(t[3] for t in walk.texts)
        images += walk.images
    return Hidden(counts, characters, images)
