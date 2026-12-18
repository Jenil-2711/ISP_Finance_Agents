---
name: explain-result
description: Turn the engine's results into a short, plain explanation that quotes the exact numbers and cites where each came from. Use at the end of every flow, before approval.
---

# 39. Explain the result in plain language

| | |
|---|---|
| **Group** | H. Explaining and deciding |
| **Done by** | AI |
| **Engine code** | Planned (Day 8): the Explainer agent. Built 18 Dec 2026 in `src/loanpilot/agents/explainer/` (no engine code of its own): the AI writes the sentences and code fills every figure from the engine's result through a slot. |

## When to use

- After any calculation the person will see.

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| results | data | Engine output |
| sources | list | Data rows, document citations, rule names |

## Steps

1. Start with the answer in one sentence.
2. Give the key numbers exactly as the engine returned them; never round differently or recalculate. (Write each as a slot, for example `{d1.rec.emi}`; code fills the engine's exact value.)
3. Cite the source of each number: data file and row, document line, or rule.
4. State the assumptions (for example "the repo rate stays at today's level").
5. List the options and what each costs; say what the person needs to decide.
6. Use short sentences and everyday words; no advice beyond the numbers.
7. Pass the text to [verify-explanation-numbers](../verify-explanation-numbers/SKILL.md).

## Output

A short explanation with numbers and sources.

## Stop and hand over if

- Any number needed is not in the engine output: ask for the calculation, do not make it up.

## Related skills

- [verify-explanation-numbers](../verify-explanation-numbers/SKILL.md)
- [request-human-approval](../request-human-approval/SKILL.md)

## Example

"Your rate went up to 8.45%. Because your EMI stayed at ₹31,361.24, your loan now ends 43 months later than planned (223 months instead of 180)." (DC05)
