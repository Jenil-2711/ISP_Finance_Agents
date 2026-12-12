---
name: build-scenario-set
description: Choose a set of what-if cases that fit the person's situation and question, such as repo rate up or down, income down, or a higher EMI. Use when the person asks what could happen.
---

# 29. Set up a scenario set

| | |
|---|---|
| **Group** | E. What-if scenarios |
| **Done by** | AI |
| **Engine code** | Code side built and tested: `loanpilot.engine.standard_scenarios` (the proposed default set) and `loanpilot.engine.Scenario`. Choosing scenarios for a person is the Scenario agent's job (Day 8). |

## When to use

- The person asks "what if"; a plan is being stress-tested before approval.

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| loan and profile | records | Current state |
| question | text | The person's concern |

## Steps

1. Start from the standard set (see the open decision): repo ±0.25 and ±0.50 points, income −20%, EMI +10%.
2. Keep only scenarios that apply: no repo scenarios for fixed-rate loans; no income scenarios if the question is only about rates.
3. Add any case the person named, in their own numbers.
4. Write each scenario as data: name, which input changes, by how much, from which date.
5. Do not calculate anything; pass the list to [run-scenarios](../run-scenarios/SKILL.md).

## Output

A list of scenarios as data.

## Stop and hand over if

- The person's case needs data LoanPilot does not have: say so.

## Open decision (proposed)

The standard scenario set and its sizes are not decided yet. Proposed: repo ±0.25 and ±0.50 points, income −20%, EMI +10%. The group agreed on 12 December 2026 to use the proposed value for now; it can be changed later.

## Related skills

- [run-scenarios](../run-scenarios/SKILL.md)
- [compare-scenarios](../compare-scenarios/SKILL.md)

## Example

DC05 (floating home loan): repo +0.50, repo −0.50, EMI +10%.
