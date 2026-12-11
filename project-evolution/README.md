# Project evolution

This folder records every upgrade and change to LoanPilot, in the order they happened. At the end of the course it becomes the showcase of how the project grew.

## Milestones

| Day | Date | Milestone | Entry |
|---|---|---|---|
| 1 | 11 Dec 2026 | Final idea chosen: LoanPilot. Repository set up. | [001](001-final-idea-and-repo-setup.md) |
| 1 | 11 Dec 2026 | Synthetic dataset designed: data dictionary and demo cases. | [002](002-synthetic-data-design.md) |
| 1 | 11 Dec 2026 | Synthetic dataset v1 generated, tested and frozen: 1,000 borrowers, 1,483 loans. | [003](003-synthetic-dataset-v1.md) |

## All entries

| # | Date | Change |
|---|---|---|
| 001 | 11 Dec 2026 (Day 1) | [Final idea chosen and repository set up](001-final-idea-and-repo-setup.md) |
| 002 | 11 Dec 2026 (Day 1) | [Synthetic dataset designed](002-synthetic-data-design.md) |
| 003 | 11 Dec 2026 (Day 1) | [Synthetic dataset v1 generated](003-synthetic-dataset-v1.md) |
| 004 | 11 Dec 2026 (Day 1) | [Group confirmations on the dataset](004-group-confirmations.md) |

The reasons behind each big choice are in the [decisions log](decisions.md).

## How this folder is organised

```
project-evolution/
  README.md                 this index: milestones and all entries
  decisions.md              decisions log: each big choice and why
  001-short-name.md         one file per change, numbered in order
  002-short-name.md
  assets/
    001-short-name/         screenshots and images for entry 001
    002-short-name/         screenshots and images for entry 002
```

## Rules

- One entry per change, numbered in order. A new entry is added with every pull request.
- Every entry uses the template below.
- Images go in `assets/<entry>/`. Keep them small: PNG or JPG, at most 1600 pixels wide and about 300 KB each.
- The milestones table lists only the major steps. The entries table lists everything.
- Every big decision is added to the [decisions log](decisions.md).

## Entry template

```markdown
# NNN. Title

**Date and day:** DD Month YYYY, Day N
**Pull request:** link

## What changed

## Why

## How to reproduce

## Result
```
