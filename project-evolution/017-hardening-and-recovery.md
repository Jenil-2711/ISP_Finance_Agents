# 017. Hardening and recovery: the store, case ids and cut-off cases

**Date and day:** 19 December 2026, Day 9
**Pull request:** none yet

## What changed

- **The SQLite store reads under its lock.** The backend runs cases on several threads over one shared connection. Writes were serialized by a lock; reads were not. Every read now goes through the same lock, so a read can never see, or sit inside, another thread's half-finished transaction.
- **A new case gets its id from the store, in one step** (`SqliteStore.add_case`). Before, `next_case_id` and `save_case` were two steps, so two threads could be given the same id and the second save would silently overwrite the first case. The Orchestrator's own lock prevented this inside the app, but the store itself allowed it. `Orchestrator.create` now uses `add_case`, and a case that breaks its own rules is refused without taking an id.
- **Recovery after a restart covers both cut-off states.** `recover` handed over a case left "analysing", but a case killed while still "new" (opened, never run) was not recovered: it would have stayed "Starting" forever. Both are now handed over with a checkpoint, and a person can resume them. This was found by killing a real server at a different moment, and checked on the real killed cases (0 of 15 cases left stuck).
- **The repo map is regenerated.** `tests/test_repo_map.py` had been failing on `main` since the previous pull request merged: the map was not regenerated when the orchestrator and backend files were added, and the earlier test run happened before those files were tracked. I should have caught that.
- Tests: a store hammered by nine threads at once, id allocation, recovery of a case that never ran (at the Orchestrator and the backend level), and the concurrency test now prints each case's state and note if it ever fails.

## Why

Plan item 5.3 (checkpoint and resume) and 5.4 (every failure ends in a hand-over): a case must never be left silently stuck, and the store must be safe under the threads the backend uses.

## Honest limits

- **One failure is still unexplained.** `test_several_cases_at_once_all_finish_and_stay_apart` failed once in a full run and then passed on every later run (more than 50 stressed runs and many full runs). I could not reproduce it, so its cause is **not known**. The changes above are real weaknesses found on the way, but I have no evidence that any of them was the cause.
- Everything runs on the demo model: no AI key is set, so none of this was measured on the live AI.

## How to reproduce

```bash
pip install -e ".[dev,web,mcp]"
python3 -m pytest -q
```

## Result

All tests pass; the secret scan is clean.
