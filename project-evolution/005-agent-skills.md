# 005. Agent skills written and the engine built

**Date and day:** 12 December 2026, Day 2
**Pull request:** [#7](https://github.com/Jenil-2711/ISP_Finance_Agents/pull/7)

## What changed

- Added the `skills/` folder: 49 skills, one folder each with a `SKILL.md`, covering every task LoanPilot's agents repeat.
- The skills are in nine groups: taking in a loan, planning, watching, re-planning after an event, what-if scenarios, refinancing, rule checks, explaining and deciding, and safety and reliability.
- Each skill lists when to use it, its inputs from dataset v1, its fixed steps, its output, when to stop and hand over, related skills and an example (from the demo cases where possible).
- Each skill names the Python function that does its calculations: 6 already exist in `src/loanpilot`, 3 exist in part, and the other 40 are marked **Planned** with the plan day.
- Added `skills/README.md`: how the agent uses the skills, the format, the rules every skill follows, the full list and the open decisions.
- Added decisions D-022 to D-031 to the [decisions log](decisions.md), and the `skills/` folder to the main README.

- Built and tested the code for 42 of the 49 skills (38 fully, 4 for their code part):
  - the calculation engine in `src/loanpilot/engine/`: schedules, total cost, offers, re-planning, scenarios, refinancing, watching and loan status;
  - `rules.py` (the rule checks), `validation.py`, `privacy.py` (hiding personal data), `profile.py`, `guards.py` (checking the AI's numbers, screening for hidden instructions), `store.py` (decisions, baselines, checkpoints) and `agent.py` (hand-over, retry, log, cost cap).
- Checked the Indian rules against official RBI sources: R1–R7 verified, R3 corrected and R5 detailed; GST at 18% added (D-025 to D-027). Updated `docs/assumptions-and-rules.md`.
- Added the engine's findings on the demo cases to `docs/demo-cases.md`, and marked Days 4 to 7 of the plan as done early.
- Had the work checked by an **independent reviewer** (a separate Claude agent that had not seen it being written). It found 22 problems: 5 high, 11 medium, 6 low. All 22 are fixed, each with tests (decisions D-029 and D-030).
- A **second independent review** checked the fixes. It confirmed 17 of the 22 and found 5 only partly fixed (privacy, the number checker, the hidden-instruction screen, blank fields, weak tests), plus 18 new problems (N1–N18), among them personal data in record keys and numbers, a GSTIN that leaked the PAN, the offer scan ignoring a lock-in, and a chosen end date passing the maximum tenure. All are fixed, each with tests (decision D-031).
- Added a per-skill test run: `tests/skill_map.py` links every skill and every review finding to its tests, `scripts/test_each_skill.py` runs each on its own, and `docs/skill-test-report.md` shows the result.

## Why

The agents do the same tasks again and again, with only the data changing. Writing each task down once, with its steps, means the agent reuses it instead of working it out each time, and keeps the split clear: code does every calculation, the AI chooses and explains, a person decides.

## How to reproduce

```bash
pip install -e ".[dev]"
pytest
python scripts/test_each_skill.py
```

Then read [`skills/README.md`](../skills/README.md).

## Result

- 49 skills: 39 done by code, 6 by the AI, 2 by the AI and code together, 2 by a person. Skill 49 (which loan to pay down first) was added for demo case DC07.
- 8 open decisions recorded in `skills/README.md`. The group agreed to use the proposed values for now (D-023).
- 5 design choices in the skills confirmed by the group (D-024).
- `pytest`: 310 passed (36 before this change).
- Per-skill run: 42 of 42 skills with code pass on their own; all 22 first-review findings and all 18 second-review findings pass on their own. `tests/test_skill_map.py` also checks that every test linked to a skill really calls that skill's code.
- The first independent review's main findings: re-planning could use contract charges and lock-ins the rules forbid; the wrong rules were listed for business loans; personal data could reach saved records and logs; a payoff just under the closing amount was handled wrongly. All fixed.
- Problems the checks found and fixed while building: a skill 49 design that ranked loans unfairly (D-028), a "keep the end date" EMI that missed its date when a reset was coming, an offer scan that used the wrong current rate, and two gaps in the number checker.
- Open for the group: demo case DC06 (the teaser comes out cheapest), and the proposed NBFC layers (D-025).
- Dataset v1 is unchanged; its checksums still match.
