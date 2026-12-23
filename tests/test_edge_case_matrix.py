"""docs/edge-case-matrix.md names the test that runs each edge case; every one of them must exist."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_every_test_named_in_the_matrix_exists():
    named = set(re.findall(r"`(test_[a-z0-9_]+)`", (ROOT / "docs" / "edge-case-matrix.md").read_text(encoding="utf-8")))
    written = {m for f in (ROOT / "tests").rglob("test_*.py") for m in re.findall(r"^def (test_\w+)", f.read_text(encoding="utf-8"), re.M)}
    assert len(named) > 80 and not named - written, sorted(named - written)


def test_every_script_named_in_the_matrix_exists():
    named = set(re.findall(r"`(?:python )?((?:scripts|3d-website)/[\w./-]+)`", (ROOT / "docs" / "edge-case-matrix.md").read_text(encoding="utf-8")))
    assert named and all((ROOT / p).is_file() for p in named), named
