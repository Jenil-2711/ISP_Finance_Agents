# 026. The news search engine inside the Refinance Monitor

**Date and day:** 20 December 2026, Day 10
**Pull request:** opened from `claude/focused-lamport-u72qzi`

## What changed

- **The news search engine** (D-062, ticket 08 of the Refinance Monitor): every 15 minutes the web server reads 29 official and newspaper sources, filters in code, has the live AI report each rate number with its exact sentence, checks every number in code, and has the engine apply a checked move to the demo borrowers' loans. A case opens through the normal route and a banner tells the person. Everything about it is in [Agents/refinance-monitor/news-search-engine/](../Agents/refinance-monitor/news-search-engine/README.md), with the owner's plan.
- New code: `src/loanpilot/news/` (sources, fetch, read, checks, store, engine, recorded news), `engine/market_move.py`, `backend/news_routes.py`; small additions to `engine/monitor.py`, `engine/offers.py`, `service.py`, `workflow/orchestrator.py`, the Monitor's "what changed" note, and the screens (banners, footer status).
- The patch was written before the Gemini work (D-061) and was merged onto it: the news reader uses the chosen live AI directly (never the demo fallback), the loop runs only when a live AI is set, the price name was updated, `httpx` and `feedparser` were added to the `web` extra, and the Gemini website test turns the news loop off so no test reads real sites. The Document Reader's `/api/{session}/check` route was catching `/api/news/check`, so the news routes are registered before it.
- Docs: the Monitor's README, role card and ticket 08; the MCP server card (the tools stay closed-world); the README, requirements, plan, Expo notes, architecture, glossary, setup and `.env.example`.
- The to-do list was trimmed at the owner's request (D-063) and the news work added to the progress tracker.

## Why

The owner wants LoanPilot to notice real changes that could affect a person's loan, matched to the loan type, without letting the AI invent a number: the AI reads, code checks, the engine calculates, the person decides.

## How to reproduce

```bash
pip install -e ".[dev,web,mcp]"
python3 -m pytest -q tests/news
uvicorn loanpilot.backend.app:app --port 8000
curl -X POST localhost:8000/api/news/replay -H 'content-type: application/json' -d '{"planted": true}'
```

## Result

31 new tests; 1,359 passing in all (the one failure needs the optional OCR engine). Replayed on the demo model: the planted article was stopped, the RBI repo hike and SBI's home-loan rise opened 11 cases for the demo borrowers, all waiting for approval, and the banners show the engine's figures with the source's sentence.

## Honest limits

- Not yet run against the live sites (the build machine could not reach them).
- The SBI article is applied on top of the RBI move for four loans (two cases each); an open decision.
- Banner only; email is not built.
