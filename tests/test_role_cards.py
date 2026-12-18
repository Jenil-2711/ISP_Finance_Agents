"""Plan item 4.1: every role card names only tools and skills that exist, and says what the agent may not do."""

import re
from pathlib import Path

import pytest

from loanpilot.engine_tools import build_registry
from loanpilot.skills import find_skill

ROOT = Path(__file__).resolve().parents[1]
CARDS = sorted((ROOT / "Agents").glob("*/role-card.md"))
SECTIONS = ("## May", "## Never", "## Stops and hands over to a person when", "## How it is tested", "## Done when")


@pytest.fixture(scope="module")
def tools():
    reg = build_registry()
    return set(reg.names()) | {"record_loan_details", "record_recommendation", "record_verdict", "choose_next_step"}  # the Document Reader's and the Planner's reporting tools and the route tool (registered per run)


def test_there_is_a_role_card_for_each_of_the_five_agents():
    assert [c.parent.name for c in CARDS] == ["document-reader", "explainer", "planner", "refinance-monitor", "scenario"]


@pytest.mark.parametrize("card", CARDS, ids=[c.parent.name for c in CARDS])
def test_a_role_card_names_only_real_tools_and_skills_and_has_every_section(card, tools):
    text = card.read_text()
    assert all(s in text for s in SECTIONS)
    line = next(l for l in text.splitlines() if l.startswith("Tools:"))
    named = re.findall(r"`([a-z_]+)`", line)
    assert all(t in tools for t in named), [t for t in named if t not in tools]
    skills = re.search(r"\*\*Skills:\*\* ([\d, ]+)", text).group(1)
    for n in re.findall(r"\d+", skills):
        find_skill(int(n))  # raises if the skill does not exist


def test_no_agent_that_must_not_calculate_has_a_tool_that_moves_money(tools):
    forbidden = {t for t in tools if set(t.split("_")) & {"pay", "transfer", "apply", "sign", "submit", "send", "execute", "approve", "confirm"}}
    assert not forbidden


def test_the_explainer_has_no_tools_and_the_planner_cannot_run_scenarios():
    explainer = (ROOT / "Agents/explainer/role-card.md").read_text()
    planner = (ROOT / "Agents/planner/role-card.md").read_text()
    assert "Tools: none" in explainer
    assert "run_standard_scenarios" not in planner and "replan_rate_change" not in planner


def test_the_monitor_card_requires_the_person_to_give_the_repricing_fee():
    monitor = (ROOT / "Agents/refinance-monitor/role-card.md").read_text()
    assert "without a conversion fee the person gave" in monitor


def test_the_planner_can_choose_the_route_and_the_route_tool_exists_in_routing():
    from loanpilot.workflow.routing import Route, route_tool
    assert "choose_next_step" in (ROOT / "Agents/planner/role-card.md").read_text()
    assert route_tool(Route("rate_change")).name == "choose_next_step"


def _numbers(text):
    out = set()
    for a, b in re.findall(r"\b(\d{2})\s*(?:-|to)\s*(\d{2})\b", text):
        out |= set(range(int(a), int(b) + 1))
    return out | {int(n) for n in re.findall(r"\b(\d{1,2})\b", text)}


@pytest.mark.parametrize("card", CARDS, ids=[c.parent.name for c in CARDS])
def test_every_tool_on_a_card_belongs_to_a_skill_the_card_lists(card):
    reg = build_registry()
    text = card.read_text()
    listed = {int(n) for n in re.findall(r"\d+", re.search(r"\*\*Skills:\*\* ([\d, ]+)", text).group(1))}
    line = next(l for l in text.splitlines() if l.startswith("Tools:"))
    for name in re.findall(r"`([a-z_]+)`", line):
        if name in reg.names() and reg._tools[name].skill != "skill loader":
            assert _numbers(reg._tools[name].skill) & listed, f"{card.parent.name}: {name} belongs to skills {reg._tools[name].skill}, not on the card's list {sorted(listed)}"


def test_the_explainer_card_gives_it_no_tools_at_all():
    line = next(l for l in (ROOT / "Agents/explainer/role-card.md").read_text().splitlines() if l.startswith("Tools:"))
    assert re.findall(r"`([a-z_]+)`", line) == []  # an empty list is the point, and this fails if a tool is ever added
