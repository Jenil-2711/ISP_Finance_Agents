# 007. Foundations for agents 2 to 5: charts, cases, routing, tools, role cards

**Date and day:** 16 December 2026, Day 6
**Pull request:** not yet opened (work is in the local workspace `dec_16_work`)

## What changed

- **Chart data** for the screens (`engine/chartdata.py`): balance, interest and principal including part-prepayments, EMI against tenure (never past the legal maximum), break-even curve, scenario rows. Checked against the engine on all 1,483 loans.
- **Case state machine** (`workflow/cases.py`): one event, one proposal, one human decision. Only a person can approve, change or reject; an unverified proposal can only be rejected; a decision is final; a forged saved case is refused.
- **Agent-chosen routing** (`workflow/routing.py`, D-039): the agents choose the next step, code enforces what is allowed (no skipping the Explainer or the number check, no approval without a passed check, repeat and step limits, three refusals hand over).
- **Tools:** 14 new, 25 in all. Values only the person can give (the lender's conversion fee, the expected investment return) are no longer tool inputs, so an agent cannot guess them (ADR 0001). **Skill loader** (`skills.py`).
- **Role cards** for all five agents, tested against the tools and skills that exist.
- **Architecture v2**, **wireframes** for the 12 screens, `.env.example` and a secret scanner.
- **Decisions:** DC06 keep the data frozen and change the story (D-038); the agents choose the route (D-039); Jenil owns every item (D-040).
- An independent review found 10 problems (a forged saved case could skip every rule, "change" worked on an unverified proposal, charts missed part-prepayments and moratorium interest, tenures past the legal maximum, an unbounded tool output, a narrow secret scanner, wrong endpoint names in the architecture, a fee an agent could set to zero, and weak tests). All are fixed with tests.

## Why

Agents 2 to 5 and the orchestrator all depend on these parts. Building them first, with the rules enforced in code, means each agent only has to be wired in.

## How to reproduce

```bash
python3 -m pytest -q
python3 scripts/secret_scan.py
```

## Result

- 596 tests pass (474 before).
- Secret scan clean. No broken links.
- Next: the Scenario and Planner agents (17 Dec).
