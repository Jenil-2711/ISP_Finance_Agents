# 003. Generate one dataset, once, and freeze it

**Date:** 11 December 2026 (Day 1) · **Status:** accepted · **Log entries:** D-003, D-012, D-013, D-019 · **Record:** [project-evolution/002](../../project-evolution/002-synthetic-data-design.md), [003](../../project-evolution/003-synthetic-dataset-v1.md)

## Decision

Generate **one dataset from a fixed seed** (`20261211`) and freeze it as **version 1** in `data/v1/`, with checksums, so it never changes by accident. Later material is added as new versions without touching v1: the 60 sample sanction letters are **dataset v1.1** in `data/v1.1/` (D-012). `sanction_letter_id` was filled in v1 for every demo loan and 50 other loans, so v1.1 only adds files (D-019).

## Why

Every part of the project and every test then works on the same data, and results can always be reproduced. The letters' format depended on what the Document Reader extracts, so writing them early would have meant rework.

## How it is kept fixed

- A single seeded generator that uses only Python's `random.random()`, which Python guarantees to give the same sequence for the same seed in every version (D-013); other draws are built on it in our own code.
- Standard library only for v1, so no library versions can drift.
- Sorted rows and fixed number formatting.
- `SHA256SUMS` for every file and a test that fails if any changes; a test that regenerates everything byte for byte; `manifest.json` with version, `as_of`, seed and row counts.
- File permissions in `.claude/settings.json` deny editing `data/v1/` and `data/v1.1/`.

## Consequences

- **Never edit `data/v1/` by hand** (project rule in `CLAUDE.md`).
- A problem found in the data is handled in the story or the code, not by changing the files. Example: demo case DC06 shows the teaser as the cheapest offer, because it is on total cost; the data was kept and the story changed (D-038).
- The `as_of` date is fixed at 11 December 2026; the generator never reads the clock.
- Changing the data would need a new version, new checksums and a new decision.
