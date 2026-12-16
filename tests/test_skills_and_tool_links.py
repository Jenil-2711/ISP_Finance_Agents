"""Plan items 2.8 and 2.9: the skill loader, and every tool linked to real skills (and every coded skill to a tool or a reason)."""

import re

import pytest

from loanpilot.engine_tools import build_registry
from loanpilot.skills import SKILLS_DIR, SkillNotFound, find_skill, list_skills, load_skill

# Skills with tested code that agents do NOT call as tools, each with the place that carries them out instead.
NOT_TOOLS = {
    2: "mask-personal-data: the runtime masks everything before the model (loanpilot.runtime)",
    3: "validate-loan-details: the Document Reader and the confirmation flow run it (loanpilot.agents.document_reader)",
    40: "verify-explanation-numbers: the Explainer's check loop runs it on the model's text (loanpilot.guards)",
    42: "record-decision: the case decision writes it (loanpilot.store, loanpilot.workflow.cases)",
    43: "save-plan-baseline: the approval step writes it (loanpilot.store)",
    44: "screen-prompt-injection: the runtime screens every document (loanpilot.runtime)",
    45: "hand-over-to-person: the runtime and cases do it (loanpilot.agent, loanpilot.workflow.cases)",
    46: "retry-failed-step: the runtime retries temporary errors (loanpilot.agent)",
    47: "save-checkpoint: hand-over saves it (loanpilot.store)",
    48: "log-and-cap-cost: the runtime logs and caps (loanpilot.agent)",
}


@pytest.fixture(scope="module")
def reg():
    return build_registry()


def numbers_in(text: str) -> set[int]:
    out = set()
    for a, b in re.findall(r"\b(\d{2})\s*(?:-|to)\s*(\d{2})\b", text):
        out |= set(range(int(a), int(b) + 1))
    return out | {int(n) for n in re.findall(r"\b(\d{2})\b", text)}


def test_every_skill_has_a_header_and_the_numbers_are_1_to_49_without_gaps():
    heads = list_skills()
    assert [h.number for h in heads] == list(range(1, 50))
    assert all(h.name and h.description and h.group and h.done_by for h in heads)
    assert len({h.name for h in heads}) == 49


def test_a_skill_can_be_found_by_name_or_number_and_loaded_in_full():
    assert find_skill("calculate-emi").number == 8 == find_skill(8).number == find_skill("08").number
    text = load_skill("replan-rate-change")
    assert text.startswith("---") and "## Steps" in text and "## Stop and hand over" in text
    with pytest.raises(SkillNotFound):
        load_skill("make-coffee")
    with pytest.raises(SkillNotFound):
        find_skill(99)


def test_the_headers_are_short_enough_to_read_before_the_full_steps():
    headers = "\n".join(f"{h.number} {h.name} {h.description}" for h in list_skills())
    full = sum(len((SKILLS_DIR / h.name / "SKILL.md").read_text()) for h in list_skills())
    assert len(headers) < full / 8  # reading every header costs a fraction of reading every skill


def test_code_skills_are_marked_as_having_code():
    by_number = {h.number: h for h in list_skills()}
    assert by_number[8].has_code and by_number[21].has_code and by_number[49].has_code
    assert not by_number[1].has_code and not by_number[14].has_code and not by_number[39].has_code  # AI skills


def test_every_tool_names_real_skills(reg):
    for name in reg.names():
        label = reg._tools[name].skill
        assert label, name
        if label == "skill loader":
            continue
        nums = numbers_in(label)
        assert nums, f"{name} names no skill number: {label}"
        assert all(1 <= n <= 49 for n in nums), (name, label)


def test_every_skill_with_code_is_a_tool_or_has_a_stated_reason(reg):
    covered = set()
    for name in reg.names():
        covered |= numbers_in(reg._tools[name].skill)
    missing = [h for h in list_skills() if h.has_code and h.number not in covered and h.number not in NOT_TOOLS]
    assert not missing, [(h.number, h.name) for h in missing]


def test_every_not_a_tool_reason_is_about_a_real_skill_with_code():
    by_number = {h.number: h for h in list_skills()}
    for n, reason in NOT_TOOLS.items():
        assert by_number[n].has_code and reason.startswith(by_number[n].name), n


def test_no_tool_exists_for_a_skill_that_only_a_person_or_the_ai_does(reg):
    ai_or_person_only = {h.number for h in list_skills() if not h.has_code}
    for name in reg.names():
        label = reg._tools[name].skill
        if label == "skill loader":
            continue
        assert not (numbers_in(label) & ai_or_person_only - {19, 29}), (name, label)  # 19 and 29 have a code part
