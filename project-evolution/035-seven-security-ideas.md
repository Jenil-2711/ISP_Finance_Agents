# 035. Seven security ideas: hidden text, reworded orders, limits, alerts

**Date and day:** 23 December 2026, Day 13

## What changed

1. **Invisible text in a PDF:** `document_reader/hidden_text.py` finds it, and the letter is handed over. Two different values for one detail make it "uncertain" (`reader.other_value`). D-080.
2. **Reworded orders:** the filter in `guards.py` covers more wordings, Hindi, Gujarati, Hinglish and base64. 120 test sentences and 140 ordinary ones are in `tests/injection_corpus.json`.
3. **The live AI:** `scripts/red_team_live.py` is ready and tested on a scripted AI. **Not run on Gemini yet: it needs the key.**
4. **Limits for each person:** `backend/limits.py`. D-081.
5. **Listed news sites only:** `news/fetch.py`. D-082.
6. **Alerts:** `backend/alerts.py`. D-083.
7. **A run log that lasts:** `backend/durable_log.py`. D-083.

**Found on the live site meanwhile:** a newspaper's "from 7.40% onwards" had been read as every home loan's new rate, with banners on the demo borrowers. Such lines are now refused. D-082.

## How to reproduce

`python scripts/attacks.py`, `python3 -m pytest -q tests/test_agent_security_2.py tests/news tests/agents/document_reader/test_hidden_text.py`.
