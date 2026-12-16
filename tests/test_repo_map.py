"""The repository map (Project-architechture/intermediate-repo-structure.md) must match the files in git."""

import importlib.util
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(shutil.which("git") is None or not (ROOT / ".git").exists(), reason="needs a git checkout")
def test_map_lists_every_tracked_file():
    tracked = subprocess.check_output(["git", "ls-files"], cwd=ROOT, text=True).splitlines()
    text = (ROOT / "Project-architechture" / "intermediate-repo-structure.md").read_text(encoding="utf-8")
    missing = [p for p in tracked if p != "Project-architechture/intermediate-repo-structure.md" and f"(../{p})" not in text and not p.startswith("data/v1.1/letters/")]
    assert not missing, f"run `python scripts/repo_map.py`; missing from the map: {missing[:5]}"
