# 010. Documentation organised into six folders

**Date and day:** 16 December 2026, Day 6
**Pull request:** none yet

## What changed

- Added 18 documents under `docs/` in six folders: `Products/` (vision, research, requirements), `Design/` (user flow, screens, agent responses), `Architecture/` (overview, agents, data model), `Engineering/` (setup, calculations, synthetic data, testing), `Planning/` (roadmap, tasks, Expo demo) and `decisions/` (001 to 003).
- `docs/Products/research.md` already existed; a table of the rules the code applies was appended.
- The README lists the new structure. The existing documents (`architecture.md`, `assumptions-and-rules.md`, `data-dictionary.md`, `plan.md` and others) were not moved, because scripts, tests and links point to them; the new pages link to them as sources.

## Why

One predictable place for each kind of document, written only from what the repository contains.

## How to reproduce

```bash
python3 -m pytest -q
```

## Result

All tests pass, including the repository map test after `python scripts/repo_map.py`.
