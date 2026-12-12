"""Checks the map of skills to tests (tests/skill_map.py), so no skill with code goes untested."""

import ast
import re
from pathlib import Path

from skill_map import COMPLETED_BY, FINDING_TESTS, SECOND_REVIEW_TESTS, SKILL_TESTS, WAITING

ROOT = Path(__file__).resolve().parents[1]
ENGINE_TEST_FILES = ["test_engine_planning.py", "test_engine_replanning.py", "test_engine_watching.py",
                     "test_rules.py", "test_guards_and_reliability.py"]


def functions_in(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return {n.name for n in tree.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")}


def engine_line(skill: str) -> str:
    text = (ROOT / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
    return re.search(r"\| \*\*Engine code\*\* \| (.*) \|", text).group(1)


def test_every_skill_is_mapped_once():
    skills = {p.name for p in (ROOT / "skills").iterdir() if (p / "SKILL.md").exists()}
    assert len(skills) == 49
    assert set(SKILL_TESTS) | set(WAITING) == skills
    assert not set(SKILL_TESTS) & set(WAITING)


def test_skills_with_code_have_tests_and_waiting_skills_have_none():
    for skill in SKILL_TESTS:
        assert engine_line(skill).startswith(("Built and tested", "Code part built", "Code side built")), skill
        assert SKILL_TESTS[skill], skill
    for skill in WAITING:
        assert engine_line(skill).startswith("Planned"), skill


def test_every_named_test_exists():
    names = (list(t for ts in SKILL_TESTS.values() for t in ts) + [t for _, ts in FINDING_TESTS.values() for t in ts]
             + [t for _, ts in SECOND_REVIEW_TESTS.values() for t in ts])
    for node in names:
        file, func = node.split("::")
        assert func in functions_in(ROOT / file), node


def test_every_engine_test_belongs_to_a_skill():
    mapped = {t for ts in SKILL_TESTS.values() for t in ts}
    for name in ENGINE_TEST_FILES:
        for func in functions_in(ROOT / "tests" / name):
            assert f"tests/{name}::{func}" in mapped, f"{name}::{func} is not linked to any skill"


def test_every_review_finding_has_a_test():
    assert len(FINDING_TESTS) == 22 and len(SECOND_REVIEW_TESTS) == 18
    for finding, (_, tests) in {**FINDING_TESTS, **SECOND_REVIEW_TESTS}.items():
        assert tests, finding
    assert set(COMPLETED_BY) <= set(FINDING_TESTS)
    assert {n for ns in COMPLETED_BY.values() for n in ns} <= set(SECOND_REVIEW_TESTS)


def _calls(tree: ast.Module) -> dict[str, set[str]]:
    """Names each top-level function calls, following calls to other functions and fixtures in the same file."""
    funcs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    direct = {}
    for name, node in funcs.items():
        called = set()
        for sub in ast.walk(node):
            if isinstance(sub, ast.Call):
                f = sub.func
                called.add(f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else "")
        called |= {a.arg for a in node.args.args}  # fixtures used by the test
        direct[name] = called
    full = {}
    for name in funcs:
        seen, todo = set(), [name]
        while todo:
            cur = todo.pop()
            for c in direct.get(cur, ()):
                if c not in seen:
                    seen.add(c)
                    if c in funcs:
                        todo.append(c)
        full[name] = seen
    return full


def test_every_linked_test_calls_its_skill():
    from skill_map import SKILL_FUNCTIONS
    assert set(SKILL_FUNCTIONS) == set(SKILL_TESTS)
    calls = {}
    for node_ids in SKILL_TESTS.values():
        for node in node_ids:
            file = node.split("::")[0]
            if file not in calls:
                calls[file] = _calls(ast.parse((ROOT / file).read_text(encoding="utf-8")))
    problems = []
    for skill, nodes in SKILL_TESTS.items():
        for node in nodes:
            file, func = node.split("::")
            if not calls[file][func] & SKILL_FUNCTIONS[skill]:
                problems.append(f"{skill}: {func}")
    assert not problems, "tests linked to a skill they never call:\n" + "\n".join(problems)
