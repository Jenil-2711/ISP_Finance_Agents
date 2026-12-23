"""Reading the sources: feeds (feedparser), pages (compared with the last copy) and an article's text. No AI here.

Every network call goes through a `Fetcher`, so tests and the recorded-news replay never touch the internet.
"""

import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Protocol

SOURCES_FILE = Path(__file__).with_name("sources.json")
USER_AGENT = "LoanPilot-news-check/1.0 (Ahmedabad University student project; reads public pages every 15 minutes)"
MAX_BYTES = 2_000_000
SAME_PAGE_SHARE = 0.2  # a page sharing less than this with its last copy is not compared with it


@dataclass(frozen=True)
class Source:
    id: str
    name: str
    tier: int
    kind: str  # rss or page
    url: str
    loan_types: tuple[str, ...] = ()
    ministry: str = ""
    rate_page: bool = False
    backups: tuple[str, ...] = ()


@dataclass(frozen=True)
class Article:
    url: str
    source_id: str
    source_name: str
    tier: int
    title: str
    text: str
    published: datetime  # aware, UTC
    recorded: bool = False  # True for the saved articles replayed when the network fails (shown as "recorded news")
    planted: bool = False  # True only for the clearly labelled planted article of the demo


class FetchError(RuntimeError):
    pass


class Fetcher(Protocol):
    def get(self, url: str) -> str: ...


class HttpFetcher:
    """httpx, with a short timeout, a plain user agent and a size limit. Raises FetchError for anything that is not a page."""

    def __init__(self, timeout: float = 20.0):
        import httpx

        self._httpx = httpx
        self._client = httpx.Client(timeout=timeout, follow_redirects=True, headers={"User-Agent": USER_AGENT})

    def get(self, url: str) -> str:
        try:
            r = self._client.get(url)
        except (self._httpx.HTTPError, self._httpx.InvalidURL, ValueError) as exc:  # an address that is not one is a failed read, never a crash
            raise FetchError(f"{type(exc).__name__}") from exc
        if r.status_code != 200:
            raise FetchError(f"status {r.status_code}")
        if len(r.content) > MAX_BYTES:
            raise FetchError("the page is too large")
        return r.text


def load_sources(path: Path = SOURCES_FILE) -> list[Source]:
    raw = json.loads(path.read_text(encoding="utf-8"))["sources"]
    out = []
    for s in raw:
        if s["tier"] not in (1, 2) or s["kind"] not in ("rss", "page"):
            raise ValueError(f"source {s['id']}: tier must be 1 or 2 and kind rss or page")
        out.append(Source(s["id"], s["name"], s["tier"], s["kind"], s["url"], tuple(s.get("loan_types", ())), s.get("ministry", ""),
                          bool(s.get("rate_page")), tuple(s.get("backups", ()))))
    if len({s.id for s in out}) != len(out):
        raise ValueError("source ids must be unique")
    return out


# ---------------------------------------------------------------- feeds
@dataclass(frozen=True)
class FeedItem:
    url: str
    title: str
    summary: str
    published: datetime | None
    extra: str = ""  # author, category: used for the PIB ministry filter


def parse_feed(text: str) -> list[FeedItem]:
    import feedparser

    feed = feedparser.parse(text)
    if feed.bozo and not feed.entries:
        raise FetchError("not a readable feed")
    items = []
    for e in feed.entries:
        url = (e.get("link") or "").strip()
        if not re.fullmatch(r"https?://[^\s\x00-\x1f]+", url):
            continue  # no link, or one that is not a plain web address (javascript:, a control character)
        stamp = e.get("published_parsed") or e.get("updated_parsed")
        published = datetime(*stamp[:6], tzinfo=timezone.utc) if stamp else None
        extra = " ".join([e.get("author", "")] + [t.get("term", "") for t in e.get("tags", []) or []])
        items.append(FeedItem(url, plain_text(e.get("title", "")), plain_text(e.get("summary", "")), published, extra))
    return items


# ---------------------------------------------------------------- pages
class _TextParser(HTMLParser):
    """The readable text of a page, one block per paragraph, heading, list item or table row (a rate stays beside its label). Scripts, styles
    and parts hidden from people are skipped: text nobody can see is never news."""

    BLOCKS = {"p", "h1", "h2", "h3", "h4", "li", "tr", "table", "div", "section", "article", "br", "title"}
    CELLS = {"td", "th"}
    SKIP = {"script", "style", "noscript", "svg", "template", "head"}
    CAN_HIDE = {"div", "span", "section", "article", "p", "td", "table"}  # always closed on a well-made page; an unclosed <li> would hide the rest
    LONG_ROW = 300  # characters: a "row" longer than this is a page laid out with a table, so it is split as usual
    HIDDEN = re.compile(r"display:none|visibility:hidden|font-size:0(?![.\d]*[1-9])")

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks: list[str] = []
        self._buf: list[str] = []
        self._skip = 0
        self._row = False  # inside a table row
        self._tables: list[bool] = []  # for each open table, whether it sits inside a row of another
        self._hide: list = []  # [tag, depth] while inside an element hidden with styling
        self.hidden_text = False  # text styled to be invisible: a sign of instructions hidden from people

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self._skip += 1
        if self._hide:
            self._hide[1] += tag == self._hide[0]
            return
        style = (dict(attrs).get("style") or "").replace(" ", "").lower()
        hidden = bool(self.HIDDEN.search(style))
        if hidden or "color:#fff" in style or "color:white" in style:
            self.hidden_text = True
        if tag == "table":
            self._flush()
            self._tables.append(self._row)
            self._row = False
        self._edge(tag)
        if tag == "tr":
            self._row = True
        if hidden and tag in self.CAN_HIDE:
            self._hide = [tag, 1]

    def handle_endtag(self, tag):
        if tag in self.SKIP and self._skip:
            self._skip -= 1
        if self._hide:
            self._hide[1] -= tag == self._hide[0]
            if not self._hide[1]:
                self._hide = []
            return
        self._edge(tag)
        if tag == "tr":
            self._row = False
        elif tag == "table":  # a page may leave out </tr>: the end of the table ends the row too
            self._row = self._tables.pop() if self._tables else False

    def _edge(self, tag):
        """The start or end of an element: a new block, or, inside a table row, only a space."""
        if tag in self.CELLS or (tag in self.BLOCKS and tag not in ("tr", "table") and self._row and sum(map(len, self._buf)) < self.LONG_ROW):
            self._buf.append(" ")
        elif tag in self.BLOCKS:
            self._flush()

    def handle_data(self, data):
        if not self._skip and not self._hide:
            self._buf.append(data)

    def _flush(self):
        text = re.sub(r"\s+", " ", "".join(self._buf)).strip()
        if text:
            self.blocks.append(text)
        self._buf = []

    def close(self):
        super().close()
        self._flush()


def page_blocks(html: str) -> tuple[list[str], bool]:
    """(the page's text blocks in order, without repeats; whether the page hides text with styling)."""
    p = _TextParser()
    p.feed(html)
    p.close()
    seen, out = set(), []
    for b in p.blocks:
        if b not in seen and len(b) >= 20:
            seen.add(b)
            out.append(b)
    return out, p.hidden_text


def plain_text(html_or_text: str) -> str:
    blocks, _ = page_blocks(f"<p>{html_or_text}</p>") if "<" in (html_or_text or "") else ([html_or_text or ""], False)
    return re.sub(r"\s+", " ", " ".join(blocks)).strip()


def new_blocks(old: list[str], new: list[str]) -> list[str]:
    """Blocks on the page now that were not on the last copy (a page with no feed is compared with its last copy)."""
    before = set(old)
    return [b for b in new if b not in before]


def looks_like(old: list[str], new: list[str]) -> bool:
    """Is this the page we know? A "verify you are human" page, an error page or an empty one shares almost nothing with the last copy. Numbers
    are left out of the comparison, so a page whose rates all changed is still the same page."""
    words = lambda blocks: {re.sub(r"[\d.,%\s]+", " ", b) for b in blocks}  # noqa: E731
    return bool(new) and (not old or len(words(old) & words(new)) >= SAME_PAGE_SHARE * len(words(old)))


def block_url(page_url: str, block: str) -> str:
    """A stable address for one new block of a page, so the same block never triggers twice."""
    return f"{page_url}#lp-{hashlib.sha256(block.encode('utf-8')).hexdigest()[:16]}"
