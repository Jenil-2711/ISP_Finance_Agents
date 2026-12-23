"""The screen flow (docs/wireframes/screen-flow.html) shows every page the live website has, and the original plan is kept as it was."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WIRE = ROOT / "docs" / "wireframes"
FLOW = (WIRE / "screen-flow.html").read_text(encoding="utf-8")


def test_every_page_of_the_website_has_a_frame_and_no_frame_is_of_a_page_that_is_gone():
    router = (ROOT / "3d-website" / "site" / "js" / "router.js").read_text(encoding="utf-8")
    routes = set(re.findall(r"^    (\w+): \(", re.search(r"const routes = \{(.*?)\n  \};", router, re.S).group(1), re.M))
    drawn = {r for attr in re.findall(r'data-route="([^"]+)"', FLOW) for r in attr.split()}
    assert len(routes) > 15 and drawn == routes, (routes - drawn, drawn - routes)


def test_nothing_in_the_current_drawings_is_marked_to_build():
    assert "to build" not in FLOW.lower()
    assert "[to build]" not in re.sub(r"\*\*\[to build\]\*\* is planned.*", "", (ROOT / "Project-architechture" / "intermediate-wireframe-source.md").read_text(encoding="utf-8"))


def test_the_two_copies_of_the_flow_are_the_same_and_the_original_plan_is_labelled():
    assert (ROOT / "Project-architechture" / "screen-flow.html").read_text(encoding="utf-8") == FLOW
    for name in ("index.html", "screen-flow.html"):
        assert "ORIGINAL PLAN, 16 December 2026" in (WIRE / "original-plan-2026-12-16" / name).read_text(encoding="utf-8")
