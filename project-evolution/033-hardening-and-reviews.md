# 033. Hardening: edge cases, failure drills and two reviews

**Date and day:** 23 December 2026, Day 13

## What changed

- **Edge-case matrix** (`docs/edge-case-matrix.md`): every row of plan section 9 and the news engine's rows, each tied to the test that runs it. New: `tests/test_edge_cases.py`, `tests/test_edge_case_matrix.py`.
- **Failure drills** (`scripts/failure_drills.py`): eight drills on real servers.
- **Security review** (`docs/reviews/security-review.md`): six findings fixed in `workflow/orchestrator.py`, `backend/app.py` and the Document Reader (`reader.py`, `ocr.py`, `webapp.py`). D-076.
- **Independent review of the news search engine** (`docs/reviews/news-search-engine-review.md`): ten findings fixed in `news/`. New: `tests/news/test_news_review.py`. D-075.
- **A second browser** (`scripts/check_second_browser.py`): every page of both websites in Firefox.
- **Layout:** long figures and long words wrap on a phone, on both websites.
- **Browser check** `check_demo_cases.js` expects the wording of D-068.
- **The day's AI spending** is added in one step (`add_spent_today`), so two runs at once cannot erase each other's.
- The offline fallback is written down (D-074).

## Why

The plan's hardening day (L8) and the first part of its testing day (L9).

## How to reproduce

```bash
python3 -m pytest -q
python scripts/failure_drills.py
```

The browser checks: see the first lines of each script.

## Result

1,535 tests pass, 0 fail. Drills: 26 of 26. Browser checks: 2,432 of 2,432 in Chromium (both websites) and 550 of 550 in Firefox.

## Not done

The live-AI runs, the rehearsals and the two tags.
