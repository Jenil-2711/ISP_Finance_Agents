---
name: detect-benchmark-change
description: Find new repo, MCLR or lender reference rate entries since the last check and list the loans they affect. Use on every scheduled check.
---

# 15. Check whether a benchmark rate has changed

| | |
|---|---|
| **Group** | C. Watching |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.engine.benchmark_changes`. Tests in `tests/test_engine_watching.py`. |

## When to use

- On each scheduled check (monthly), or when new rate data is loaded.

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| last check date | date | Saved by [save-checkpoint](../save-checkpoint/SKILL.md) |
| benchmark histories | tables | `benchmark_rates.csv`, `lender_internal_rates.csv` |
| loans | table | Open floating loans |

## Steps

1. List every benchmark entry with an effective date after the last check.
2. For each change, note the benchmark, old value, new value and the size of the change.
3. Find open floating loans that use that benchmark (and that lender, for MCLR and reference rates).
4. Save the new check date.

## Output

A list of changes, each with the loans it affects.

## Stop and hand over if

- The rate data has a gap or a value outside the test bounds: stop and report.

## Related skills

- [calculate-next-reset-rate](../calculate-next-reset-rate/SKILL.md)
- [replan-rate-change](../replan-rate-change/SKILL.md)
- [choose-calculations-for-event](../choose-calculations-for-event/SKILL.md)

## Example

The repo rate rose on 4 December 2026; DC01's loan reset on 10 December 2026 and now charges 9.40%.
