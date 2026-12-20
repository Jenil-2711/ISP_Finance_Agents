"""Screens 1 to 3 (portfolio, loan detail, event simulator): the data they show, the routes that serve them, and the display helpers.

The pages themselves are checked in a real browser by `scripts/check_screens.js` (plan section 9: UI tests against a written checklist).
Here we prove what can be proved in code: the engine's rate story is coherent for every loan, the endpoints return what the pages need,
the page files make no request to the internet, and the ₹ and date helpers never change a digit.
"""

import json
import re
import shutil
import subprocess
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from loanpilot.backend.app import WEB, create_app
from loanpilot.service import LoanPilotService

NODE = shutil.which("node")
needs_node = pytest.mark.skipif(NODE is None, reason="Node is not installed")


@pytest.fixture(scope="module")
def svc():
    return LoanPilotService()


@pytest.fixture
def client(svc, tmp_path):
    return TestClient(create_app(data_dir=tmp_path / "data", svc=svc))


# ================================================================ the engine's rate story (what "rate = benchmark + spread" shows)
def test_the_rate_story_adds_up_for_every_loan_in_the_data(svc):
    floating = fixed = 0
    for loan_id, row in svc.loans.items():
        story = svc.rate_story(loan_id)
        assert story["loan_id"] == loan_id and story["rate_type"] == row["rate_type"]
        if row["rate_type"] == "fixed":
            fixed += 1
            assert story["rate_pct"] == row["fixed_rate_pct"] and "next_reset" not in story  # one rate, no resets
            continue
        floating += 1
        assert Decimal(story["benchmark_at_last_reset"]) + Decimal(story["spread_pct"]) == Decimal(story["rate_pct"]), loan_id  # "8.45% = repo 5.50 + spread 2.95"
        assert Decimal(story["rate_pct"]) + Decimal(story["next_change_pct"]) == Decimal(story["next_rate_pct"]), loan_id
        assert story["last_reset"] <= svc.as_of < story["next_reset"]
    assert floating > 500 and fixed > 500  # both kinds are really in the data


def test_dc05_the_rate_story_matches_the_demo(svc):
    story = svc.rate_story("LN00005")
    assert (story["benchmark_type"], str(story["spread_pct"]), str(story["rate_pct"]), str(story["benchmark_at_last_reset"]), str(story["benchmark_now"])) == ("repo", "2.95", "8.45", "5.50", "6.00")
    assert (str(story["next_rate_pct"]), str(story["next_change_pct"]), str(story["next_reset"])) == ("8.95", "0.50", "2027-02-18")


# ================================================================ what the endpoints give the pages
def test_the_loan_and_borrower_endpoints_carry_the_rate_story(client):
    loan = client.get("/api/loans/LN00005").json()
    assert loan["rate_story"]["rate_pct"] == "8.45" and loan["rate_story"]["next_rate_pct"] == "8.95" and loan["rate_story"]["next_change_pct"] == "0.50"
    b = client.get("/api/borrowers/B0007").json()  # DC07: three loans
    assert len(b["loans"]) == 3 and all("rate_story" in l and l["rate_story"]["loan_id"] == l["loan_id"] for l in b["loans"])
    assert {l["rate_story"]["rate_type"] for l in b["loans"]} <= {"fixed", "floating"}


def test_the_portfolio_months_left_is_the_projected_figure_dc05(client):
    d = client.get("/api/borrowers/B0005").json()
    assert d["loans"][0]["status"]["months_left_projected"] == 171  # the real months left, not 162 (plan case DC05)


def test_the_benchmark_changes_endpoint_lists_what_the_engine_found(client):
    d = client.get("/api/benchmark-changes").json()
    first = d["changes"][0]
    assert (first["benchmark_type"], first["effective_date"], first["old_pct"], first["new_pct"], first["lender_id"]) == ("repo", "2026-12-04", "5.50", "6.00", None)
    assert first["loans_affected"] == 379
    dates = [c["effective_date"] for c in d["changes"]]
    assert dates == sorted(dates, reverse=True)  # newest first
    assert "2026-10-07" in dates


def test_the_benchmark_changes_endpoint_filters_and_refuses_bad_input(client):
    recent = client.get("/api/benchmark-changes?since=2026-11-01").json()
    assert [c["effective_date"] for c in recent["changes"]] == ["2026-12-04"]
    assert len(client.get("/api/benchmark-changes?limit=1").json()["changes"]) == 1
    assert len(client.get("/api/benchmark-changes?limit=100000").json()["changes"]) <= 50  # never unbounded
    assert client.get("/api/benchmark-changes?since=yesterday").status_code == 422
    assert client.get("/api/benchmark-changes?until=2026-13-45").status_code == 422
    late = client.get("/api/benchmark-changes?since=2030-01-01")  # later than the data goes: a clear refusal, never a server error
    assert late.status_code == 422 and "later than" in late.json()["detail"]
    assert client.get("/api/benchmark-changes?since=2026-12-05").json()["changes"] == []  # nothing since the last change


# ================================================================ the page routes
def test_the_home_page_is_the_one_page_and_points_only_at_its_own_files(client):
    page = client.get("/")
    assert page.status_code == 200 and "text/html" in page.headers["content-type"]
    scripts = re.findall(r'<script src="([^"]+)"', page.text) + re.findall(r'<link rel="stylesheet" href="([^"]+)"', page.text)
    assert scripts == ["/static/format.js", "/static/charts.js", "/static/shell.js", "/static/case-logic.js", "/static/cases.js", "/static/app.js", "/static/shell.css", "/static/style.css"]
    for path in scripts:
        r = client.get(path)
        assert r.status_code == 200 and r.headers["cache-control"] == "no-cache" and len(r.text) > 200


def test_only_the_listed_files_are_served_under_static(client):
    assert client.get("/static/shell.js").headers["content-type"].startswith("text/javascript") and client.get("/static/shell.css").headers["content-type"].startswith("text/css")
    for path in ("/static/index.html", "/static/../index.html", "/static/..%2Fapp.py", "/static/nope.js", "/static/%2e%2e/app.py", "/static/__init__.py", "/static/"):
        assert client.get(path).status_code in (404, 405), path
    assert client.get("/static/app.js").headers["content-type"].startswith("text/javascript")
    assert client.get("/static/style.css").headers["content-type"].startswith("text/css")


def test_the_document_reader_screen_moved_to_upload_and_still_works(client):
    page = client.get("/upload")
    assert page.status_code == 200 and "text/html" in page.headers["content-type"]
    assert page.text != client.get("/").text and "/api/read" in page.text  # it is the reader's own page, not the home page
    assert client.get("/api/samples").status_code == 200 and client.post("/api/read-sample/SL0001").status_code == 200


def test_the_page_files_ask_for_nothing_from_the_internet():
    """The Expo laptop may have no network: no script, style, font or image may be fetched from outside."""
    pages = [p for p in WEB.iterdir() if p.suffix in (".html", ".js", ".css")]
    assert {p.name for p in pages} >= {"index.html", "confirm.html", "app.js", "charts.js", "format.js", "shell.js", "shell.css", "style.css", "case-logic.js", "cases.js"}  # every screen is in this one folder
    for path in pages:
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"""(?:src|href)\s*=\s*["']\s*(?:https?:)?//""", text), path.name
        assert not re.search(r"""url\(\s*["']?\s*(?:https?:)?//""", text), path.name
        assert not re.search(r"""fetch\(\s*["'`]\s*https?:""", text), path.name
        assert "cdn." not in text.lower() and "googleapis" not in text.lower(), path.name


def test_the_pages_do_no_arithmetic_on_money():
    """Every figure comes from the engine as text. The page code may compare a value with zero or with another, never add, subtract or multiply one.
    Two small functions in case-logic.js are the only exceptions, and they are not money: `share` sizes a bar and `seconds` measures time between two events."""
    js = (WEB / "app.js").read_text(encoding="utf-8")
    assert not re.search(r"(parseFloat|parseInt|toFixed|Math\.(round|floor|ceil))\s*\(", js)
    assert not re.search(r"Number\([^)]*\)\s*[-+*/]\s*Number\(", js)  # no sums of two values
    assert len(re.findall(r"Number\(", js)) <= 5  # only the "is it zero / has it moved" comparisons
    pages = (WEB / "cases.js").read_text(encoding="utf-8")
    assert not re.search(r"(parseFloat|parseInt|toFixed|Number\(|Math\.)", pages)  # the five case pages calculate nothing at all
    logic = (WEB / "case-logic.js").read_text(encoding="utf-8")
    for name in ("share", "seconds"):  # take the two layout and time helpers out, and nothing that calculates is left
        start = logic.index(f"function {name}(")
        logic = logic[:start] + logic[logic.index("\n  }\n", start) + 5:]
    assert not re.search(r"(parseFloat|parseInt|toFixed|Number\(|Math\.)", logic)


# ================================================================ the display helpers (run through Node)
def node(script: str):
    out = subprocess.run([NODE, "-e", script], cwd=WEB, capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


@needs_node
@pytest.mark.parametrize("text,expected", [
    ("5500000", "₹55,00,000"), ("3023269.56", "₹30,23,269.56"), ("31361.24", "₹31,361.24"), ("999", "₹999"), ("1000", "₹1,000"), ("100000", "₹1,00,000"),
    ("0", "₹0"), ("0.50", "₹0.50"), ("12345678901234567890.123456789", "₹1,23,45,67,89,01,23,45,67,890.123456789"), ("-12345.5", "-₹12,345.5"),
    (None, "—"), ("", "—"),
])
def test_money_is_written_with_indian_grouping_and_never_loses_a_digit(text, expected):
    assert node(f"console.log(JSON.stringify(require('./format.js').inr({json.dumps(text)})))") == expected


@needs_node
def test_dates_percentages_counts_and_words():
    out = node("const F=require('./format.js');console.log(JSON.stringify([F.date('2027-02-18'),F.date('2026-12-04'),F.date('2026-01-09'),F.date(null),F.pct('8.45'),F.pct(null),F.plain('379'),F.plain('1234567'),F.months(1),F.months(171),F.words('rate_change'),F.words('not affordable')]))")
    assert out == ["18 Feb 2027", "4 Dec 2026", "9 Jan 2026", "—", "8.45%", "—", "379", "12,34,567", "1 month", "171 months", "Rate change", "Not affordable"]


@needs_node
def test_text_from_the_server_is_never_shown_as_markup():
    out = node("const F=require('./format.js');console.log(JSON.stringify([F.esc('<img src=x onerror=alert(1)>'),F.esc(`a&b\"c'd`),F.inr('<b>9</b>'),F.date('<i>'),F.pct('8<script>'),F.esc(null)]))")
    assert "<" not in "".join(out) and out[0] == "&lt;img src=x onerror=alert(1)&gt;" and out[5] == ""
    assert out[2] == "&lt;b&gt;9&lt;/b&gt;" and out[3] == "&lt;i&gt;"


@needs_node
def test_every_rupee_label_on_a_chart_is_a_figure_the_engine_gave(svc):
    """The charts may position numbers but never show one they worked out: every label starting with ₹ must be the engine's own text for a point."""
    ch = svc.loan_charts("LN00005")
    data = json.loads(json.dumps(ch, default=str))
    out = node(f"""
      const F=require('./format.js'), C=require('./charts.js'); const d={json.dumps(data)};
      const shown=[];
      for (const w of [340, 560, 680]) {{
        C.size(w);
        for (const svg of [C.balance(d.balance,d.emis_paid,'start'), C.interestPrincipal(d.interest_principal,d.emis_paid), C.emiTenure(d.emi_vs_tenure)]) {{
          for (const m of svg.matchAll(/>(₹[^<]*)</g)) shown.push(m[1]);
          for (const m of svg.matchAll(/<title>[^<]*<\\/title>/g)) shown.push(...(m[0].match(/₹\\d[\\d,]*\\d(?:\\.\\d+)?/g)||[]));
        }}
      }}
      const allowed=new Set(['₹0']);
      d.balance.forEach(p=>allowed.add(F.inr(p.balance)));
      d.interest_principal.forEach(r=>{{allowed.add(F.inr(r.interest));allowed.add(F.inr(r.principal));allowed.add(F.inr(r.paid));}});
      d.emi_vs_tenure.forEach(r=>{{allowed.add(F.inr(r.emi));allowed.add(F.inr(r.total_interest));}});
      console.log(JSON.stringify({{count: shown.length, stray: [...new Set(shown)].filter(s=>!allowed.has(s))}}));
    """)
    assert out["count"] > 100 and out["stray"] == []


@needs_node
def test_charts_survive_empty_and_tiny_series():
    out = node("""const C=require('./charts.js');C.size(300);
      console.log(JSON.stringify([C.balance([],0,''), C.balance(null,0,''), C.interestPrincipal([],0), C.emiTenure([]), C.balance([{month:0,balance:'0.00',due_date:null},{month:1,balance:'0.00',due_date:'2027-01-05'}],1,'x').includes('<svg')]));""")
    assert all("No " in x for x in out[:4]) and out[4] is True  # a clear message, never an exception or a blank


# ================================================================ the bar and footer every screen shares (shell.js)
@needs_node
def test_the_bars_links_follow_the_borrower_and_the_loan_and_mark_the_page():
    out = node("""const S=require('./shell.js');
      const none={borrower:null,loan:null,case:null,active:'home'}, b={borrower:'B0005',loan:null,case:null,active:'portfolio'}, l={borrower:'B0005',loan:'LN00005',case:null,active:'loan'}, up={borrower:'B0005',loan:'LN00005',case:'CASE-0003',active:'upload'};
      console.log(JSON.stringify([S.navItems(none),S.navItems(b),S.navItems(l),S.navItems(up),S.navItems({borrower:'B0005',loan:null,case:null,active:'events'}),S.navItems({borrower:'B0005',loan:null,case:'CASE-0003',active:'case'})]))""")
    none, b, l, up, ev, case = out
    assert none == [["Portfolio", "/#/", True], ["Loan", None, False], ["Rules", None, False], ["Events", None, False], ["Trace", None, False], ["Upload a letter", "/upload", False]]  # nothing to open yet: only the portfolio list and the upload screen
    assert b == [["Portfolio", "/#/portfolio/B0005", True], ["Loan", None, False], ["Rules", None, False], ["Events", "/#/events/B0005", False], ["Trace", None, False], ["Upload a letter", "/upload", False]]
    assert l[1] == ["Loan", "/#/loan/LN00005", True] and l[0][2] is False and l[2] == ["Rules", "/#/rules/LN00005", False]
    assert up[5] == ["Upload a letter", "/upload", True] and up[1] == ["Loan", "/#/loan/LN00005", False] and up[4] == ["Trace", "/#/trace/CASE-0003", False]  # screen 9 keeps the loan and the case you were on, and is the marked page
    assert ev[3] == ["Events", "/#/events/B0005", True]
    assert case[4] == ["Trace", "/#/trace/CASE-0003", True]  # every case page marks Trace
    rules = node("const S=require('./shell.js'); console.log(JSON.stringify(S.navItems({borrower:'B0008',loan:'LN00010',case:null,active:'rules'})))")
    assert rules[2] == ["Rules", "/#/rules/LN00010", True] and sum(1 for _, _, on in rules if on) == 1  # the rules panel marks Rules
    for items in out:  # every link goes to a page that exists: the home page (with a hash route) or the upload screen
        assert all(href is None or href == "/upload" or href.startswith("/#/") for _, href, _ in items)
        assert sum(1 for _, _, on in items if on) <= 1  # at most one page is marked


@needs_node
@pytest.mark.parametrize("raw,expected", [("B0005", "B0005"), (" b0007 ", "B0007"), ("b1000", "B1000"), ("B005", None), ("B00005", None), ("LN00005", None), ("", None), (None, None), ("B0005; drop", None), ("<b>", None), ("B000５", None)])
def test_a_borrower_id_typed_in_the_bar_is_checked(raw, expected):
    assert node(f"console.log(JSON.stringify(require('./shell.js').borrowerId({json.dumps(raw)})))") == expected


def test_every_screen_uses_the_one_shared_bar_and_nothing_draws_its_own():
    site = (WEB / "index.html").read_text(encoding="utf-8")
    upload = (WEB / "confirm.html").read_text(encoding="utf-8")
    app = (WEB / "app.js").read_text(encoding="utf-8")
    assert 'id="lp-top"' in site and 'id="lp-foot"' in site and "/static/shell.js" in site and "/static/shell.css" in site  # the website page
    assert "/static/shell.js" in upload and "Shell.mount({active:'upload'})" in upload and "location.pathname==='/upload'" in upload  # screen 9 in website mode
    assert "Shell.mount" in app and "renderNav" not in app and "localStorage" not in app  # the SPA no longer draws or stores any of it itself
    assert "picker" not in site.lower()  # the picker comes from the shell


def test_screen_12_is_linked_from_every_footer_needs_no_id_and_says_what_it_must():
    """Screen 12, the full disclaimer and privacy note: one link in the shared footer (so every screen has it), a page that needs no id."""
    shell = (WEB / "shell.js").read_text(encoding="utf-8")
    app = (WEB / "app.js").read_text(encoding="utf-8")
    assert '<a href="/#/about">Disclaimer and privacy</a>' in shell and shell.count("${ABOUT}") == 2  # the first footer and the full one
    assert "about: () => about()," in app and "const NO_ID = ['home', 'about'];" in app and "!NO_ID.includes(state.view) && !id" in app
    page = app.split("async function about()", 1)[1].split("// ----", 1)[0]
    for must in ("Educational project, not financial advice.", "confirm every number with your bank", "cannot move money, apply for a loan or switch a loan",
                 "never from the AI", "R8 (GST at 18%) rests on secondary sources only", "made up", "PAN, Aadhaar", "never shown, logged or sent to the AI"):
        assert must in page, must
    assert "F.esc(h.dataset_version)" in page and "F.esc(F.date(h.as_of))" in page  # server text is escaped


def test_screen_9_run_on_its_own_asks_for_no_website_file():
    """The Document Reader's small app has no /static route: its page may ask for the shared bar only when the backend serves it at /upload."""
    from loanpilot.agents.document_reader.webapp import app as reader

    own = TestClient(reader)
    page = own.get("/").text
    assert 'src="/static' not in page and 'href="/static' not in page  # no tag asks for a website file
    assert page.count("/static/shell.js") == 1 and "if(location.pathname==='/upload')" in page.split("/static/shell.js")[0].rsplit("<script>", 1)[1]  # the only mention is inside the /upload-only branch
    assert own.get("/static/shell.js").status_code == 404  # and indeed nothing is served there
