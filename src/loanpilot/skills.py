"""The skill loader (plan item 2.8): an agent reads each skill's short header first, and the full steps only when it needs them.

Skills live in `skills/<name>/SKILL.md`. The header is the skill's number, name, description, group, who does it and
whether tested code exists for it. `load_skill` returns the whole file.
"""

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parents[2] / "skills"


class SkillNotFound(ValueError):
    pass


@dataclass(frozen=True)
class SkillHeader:
    number: int
    name: str
    description: str
    group: str
    done_by: str
    has_code: bool  # tested code exists for this skill (or for its code part)


def _parse(path: Path) -> SkillHeader:
    text = path.read_text(encoding="utf-8")
    front = re.match(r"---\n(.*?)\n---", text, re.S)
    meta = dict(re.findall(r"^(\w+):\s*(.+)$", front.group(1), re.M)) if front else {}
    number = re.search(r"^# (\d+)\. ", text, re.M)
    cell = lambda label: (re.search(rf"\*\*{label}\*\* \| (.+?) \|", text) or [None, ""])[1]  # noqa: E731
    return SkillHeader(
        int(number.group(1)) if number else 0, meta.get("name", path.parent.name), meta.get("description", ""),
        cell("Group"), cell("Done by"), "Built and tested" in cell("Engine code") or "built and tested" in cell("Engine code"),
    )


@lru_cache(maxsize=1)
def list_skills() -> tuple[SkillHeader, ...]:
    """Every skill's header, in number order. Cheap: this is all an agent reads to decide what it needs."""
    return tuple(sorted((_parse(p) for p in SKILLS_DIR.glob("*/SKILL.md")), key=lambda h: h.number))


def find_skill(name_or_number: str | int) -> SkillHeader:
    key = str(name_or_number).strip().lower()
    for h in list_skills():
        if key == h.name.lower() or key == str(h.number) or key.lstrip("0") == str(h.number):
            return h
    raise SkillNotFound(f"there is no skill {name_or_number!r}")


def load_skill(name_or_number: str | int) -> str:
    """The full SKILL.md of one skill (its inputs, fixed steps, output and when to stop)."""
    h = find_skill(name_or_number)
    return (SKILLS_DIR / h.name / "SKILL.md").read_text(encoding="utf-8")
