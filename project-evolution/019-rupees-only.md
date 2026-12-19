# 019. Rupees only, everywhere

**Date and day:** 19 December 2026, Day 9
**Pull request:** none yet

## What changed

- **Every amount in the system is in rupees** (D-051): the AI-cost display and caps (`llm.py`, `agent.py`, the Document Reader's web app), `.env.example`, the setup and architecture docs. No dollar appears anywhere.
- The AI-cost **prices (3 and 15 per million tokens) and caps (2 per case, 20 per day) stay as placeholders, now written as rupees**. They are not a real price list and not converted from dollars; they understate what a real AI would cost. The comments say so.
- `/api/health` now reports `"currency": "rupees"`.
- **A live rupee-dollar rate checker is recorded as a later item and not built**, so a provider's dollar prices can be converted automatically one day. Until then whoever sets real prices converts them by hand.

## Why

The owner chose rupees as the one currency of the whole system and asked that the rate checker come later.

## Honest limits

- The placeholder prices and caps are not real numbers.
- The rate checker does not exist yet.

## How to reproduce

```bash
python3 -m pytest -q
```

## Result

All tests pass (1,164, the same count as before: the existing health test gained one check).
