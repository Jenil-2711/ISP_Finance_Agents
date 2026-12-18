# 07: Accuracy over every loan

**What to build:** a sweep over every open loan: each figure parsed back and compared with the engine, every corrupted text refused.

**Blocked by:** 02, 05

**Status:** done

- [x] 1,483 loans, 5,940 figures, none differing; 1,488 corrupted texts, all refused; 62 loans with no recommendation to explain
- [x] A sample runs in the normal test suite; the report states its scope

## Comments

Done 18 Dec 2026. `python -m loanpilot.agents.explainer.explainer_eval` (about 40 seconds).
