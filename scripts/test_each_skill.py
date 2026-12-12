"""Run every skill's tests on their own, and every review finding's tests, then write
docs/skill-test-report.md.

    python scripts/test_each_skill.py

Each skill runs in a separate pytest process with only its own tests, so a skill passes only on
the strength of tests that check it. Exits with an error if any skill or finding fails.
"""

import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))

from skill_map import COMPLETED_BY, FINDING_TESTS, SECOND_REVIEW_TESTS, SKILL_TESTS, WAITING  # noqa: E402

GROUPS = {"A": "Taking in a loan", "B": "Planning", "C": "Watching", "D": "Re-planning after an event", "E": "What-if scenarios",
          "F": "Refinancing and balance transfer", "G": "Rule checks", "H": "Explaining and deciding", "I": "Safety and reliability"}


def skill_info(skill: str) -> tuple[int, str, str, str]:
    text = (ROOT / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
    num, title = re.search(r"^# (\d+)\. (.+)$", text, re.M).groups()
    group = re.search(r"\| \*\*Group\*\* \| (\w)\.", text).group(1)
    who = re.search(r"\| \*\*Done by\*\* \| (.+?) \|", text).group(1)
    return int(num), title, group, who


def run(nodes: list[str]) -> tuple[int, int, list[str]]:
    """Run these tests alone. Returns (passed, total, names of failures)."""
    with tempfile.TemporaryDirectory() as tmp:
        xml = Path(tmp) / "result.xml"
        subprocess.run([sys.executable, "-m", "pytest", "-q", "--tb=no", "-p", "no:cacheprovider", f"--junitxml={xml}", *nodes],
                       cwd=ROOT, capture_output=True, text=True)
        suite = ET.parse(xml).getroot()
        suite = suite.find("testsuite") if suite.tag == "testsuites" else suite
        cases = suite.findall("testcase")
        failed = [c.get("name") for c in cases if c.find("failure") is not None or c.find("error") is not None]
        skipped = sum(1 for c in cases if c.find("skipped") is not None)
        return len(cases) - len(failed) - skipped, len(cases), failed


def main() -> int:
    skills = sorted((skill_info(s), s) for s in list(SKILL_TESTS) + list(WAITING))
    rows, bad = [], []
    for (num, title, group, who), skill in skills:
        if skill in WAITING:
            rows.append((group, f"| {num:02d} | {title} | {who} | — | — | ⏳ waits for the {WAITING[skill]} |"))
            continue
        passed, total, failed = run(sorted(set(SKILL_TESTS[skill])))
        status = "✅ pass" if passed == total and total > 0 else "❌ FAIL: " + ", ".join(failed)
        if not (passed == total and total > 0):
            bad.append(skill)
        rows.append((group, f"| {num:02d} | {title} | {who} | {len(set(SKILL_TESTS[skill]))} | {passed}/{total} | {status} |"))
        print(f"{num:02d} {skill}: {passed}/{total}", flush=True)

    def run_findings(findings: dict, completed: dict) -> list[str]:
        out = []
        for finding, (what, nodes) in findings.items():
            extra = [n for f in completed.get(finding, []) for n in SECOND_REVIEW_TESTS[f][1]]
            passed, total, failed = run(sorted(set(nodes + extra)))
            ok = passed == total and total > 0
            if not ok:
                bad.append(finding)
            label = "✅ fixed and tested"
            if finding in completed:
                label += f" (completed after the second review: {', '.join(completed[finding])})"
            out.append(f"| {finding} | {what} | {passed}/{total} | {label if ok else '❌ FAIL: ' + ', '.join(failed)} |")
            print(f"{finding}: {passed}/{total}", flush=True)
        return out

    finding_rows = run_findings(FINDING_TESTS, COMPLETED_BY)
    second_rows = run_findings(SECOND_REVIEW_TESTS, {})

    all_passed, all_total, all_failed = run(["tests"])
    built = len(SKILL_TESTS)
    lines = [
        "# Skill test report",
        "",
        f"Made by `python scripts/test_each_skill.py` on {date.today().isoformat()}. Each skill's tests run on their own, in a separate pytest process.",
        "",
        "## Summary",
        "",
        "| | |",
        "|---|---|",
        f"| Skills with code, tested on their own | {built - sum(1 for s in SKILL_TESTS if s in bad)} of {built} pass |",
        f"| Skills waiting for the AI model or the interface | {len(WAITING)} (no code yet, so nothing to test) |",
        f"| First review findings, tested on their own | {len(FINDING_TESTS) - sum(1 for f in FINDING_TESTS if f in bad)} of {len(FINDING_TESTS)} pass |",
        f"| Second review findings, tested on their own | {len(SECOND_REVIEW_TESTS) - sum(1 for f in SECOND_REVIEW_TESTS if f in bad)} of {len(SECOND_REVIEW_TESTS)} pass |",
        f"| Whole test suite | {all_passed} of {all_total} pass |",
        "",
        "## Each skill",
        "",
        "Tests = test functions linked to the skill in `tests/skill_map.py`. Cases = test cases run (a test with several examples counts each one).",
    ]
    for g in GROUPS:
        lines += ["", f"### {g}. {GROUPS[g]}", "", "| # | Skill | Done by | Tests | Cases passed | Result |", "|---|---|---|---|---|---|"]
        lines += [r for grp, r in rows if grp == g]
    lines += ["", "## Findings of the first independent review", "",
              "Each finding's tests also run on their own. The second review found five of these only partly fixed; "
              "they were completed and their extra tests are included here.", "",
              "| Finding | What was wrong | Cases passed | Result |", "|---|---|---|---|", *finding_rows,
              "", "## Findings of the second independent review", "",
              "| Finding | What was wrong | Cases passed | Result |", "|---|---|---|---|", *second_rows, ""]
    (ROOT / "docs" / "skill-test-report.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"whole suite: {all_passed}/{all_total}; failing: {bad or 'none'}")
    return 1 if bad or all_failed else 0


if __name__ == "__main__":
    sys.exit(main())
