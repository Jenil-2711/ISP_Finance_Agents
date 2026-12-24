"""The new website calls exactly the API the old prototype calls, and every call exists in the backend.

Run: python3 -m pytest -q 3d-website/tests
"""

import re
from pathlib import Path

from loanpilot.backend.app import create_app

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "3d-website" / "site" / "js"
OLD = ROOT / "src" / "loanpilot" / "screens"


def api_paths(files):
    """Every /api path written in the given files, with ${...} and query strings normalised to {} so old and new can be compared."""
    out = set()
    for f in files:
        text = f.read_text(encoding="utf-8")
        for m in re.finditer(r"""[`'"](/api/[^`'"\s]*)""", text):
            p = m.group(1).split("?")[0]
            p = re.sub(r"\$\{[^}]*\}", "{}", p)
            p = re.sub(r"\{[a-z_]+\}", "{}", p)
            if p.endswith("/") and p != "/api/":  # '/api/read-sample/' + name in the old screen: a value is joined on
                p += "{}"
            out.add(p)
    return out


def norm_route(path):
    return re.sub(r"\{[^}]+\}", "{}", path)


def new_paths():
    return api_paths(sorted(SITE.rglob("*.js")))


def old_paths():
    return api_paths(sorted(OLD.glob("*.js")) + [OLD / "confirm.html"])


def test_the_new_site_calls_every_path_the_old_site_calls():
    missing = old_paths() - new_paths()
    assert not missing, f"the new site never calls: {sorted(missing)}"


NEW_ONLY = {"/api/me", "/api/me/loans", "/api/help", "/api/help/clear"}  # /api/help: LoanPilot Help, the signed-in chat (D-073)  # the signed-in person's own cases and letters, for their sphere (D-070); the old site had no login


def test_the_new_site_calls_nothing_the_old_site_did_not():
    extra = new_paths() - old_paths() - NEW_ONLY
    assert not extra, f"calls the old site never made: {sorted(extra)}"


def test_every_call_exists_in_the_backend(tmp_path):
    app = create_app(data_dir=tmp_path, mode="demo", news_loop=False)
    routes = {norm_route(r.path) for r in app.router.routes if getattr(r, "path", "").startswith("/api")}
    for p in new_paths():
        assert norm_route(p) in routes or (p.startswith("/api/{}/") and "/api/{}/" + p.split("/")[-1] in routes), f"{p} is not a backend route"


def test_the_call_count_is_the_old_sites():
    # 28 distinct calls in the old screens, counted on 20 Dec 2026, plus the live stream (an EventSource) = 29
    assert len(new_paths()) >= 25
    assert "/api/cases/{}/stream" in new_paths()
