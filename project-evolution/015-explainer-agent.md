# 015. The Explainer agent

**Date and day:** 18 December 2026, Day 8
**Pull request:** none yet

## What changed

- Built agent 5, the Explainer, with the full procedure in order: grilling (E1 to E11) first, a throwaway prototype (version B chosen), spec, seven tickets, build, an independent review (2 High findings, all fixed or stated as limits) and a look-back. Code: `src/loanpilot/agents/explainer/` (`explainer.py`, `slots.py`, `explainer_eval.py`); tests: `tests/agents/explainer/` (127); folder: `Agents/explainer/`.
- **The Explainer writes no figure** (D-046): the AI writes sentences with slots such as `{d1.rec.emi}`, code fills each with the engine's exact value, marks it as an engine figure and lists its source. Digits, number words, other options' figures in the wrong sentence, forbidden phrases and markup are refused; three tries, then a hand-over with the engine's figures as a plain table. The estimate note, assumptions and other notes are fixed sentences added by code.
- Shared: `numbers_in` moved to `agents/common.py` and made stricter (normalised text, more quantity words, Roman numerals, letters outside plain English); `inr` moved to `money.py` and the Monitor's own texts now use it.
- Skill 40's text corrected from one retry to three, as the role card and the route say; skill 39's status updated.
- A limit stated plainly: no code can fully check that the AI's words are true (direction words such as "higher" or "old").

## Why

Plan item 4.5. The plan's check is "no explanation reaches the person unless every number matches the engine"; slots make that true by construction for figures, and the sweep proves it on every open loan.

## How to reproduce

```bash
pip install -e ".[dev,web,mcp]"
python3 -m pytest -q
python -m loanpilot.agents.explainer.explainer_eval
```

## Result

All tests pass. On 1,483 loans and 1,000 borrowers: 2,476 explanations, 21,302 figures, every one equal to the engine's, and 2,967 corrupted texts each refused for the right reason. 31 enforcement rules broken on purpose are all caught.
