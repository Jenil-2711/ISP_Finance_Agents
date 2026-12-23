# 034. The course deck on agent security: six points added

**Date and day:** 23 December 2026, Day 13

## What changed

The deck "Securing your agentic AI app" was compared with the project. Its five protections were already there; these six points were not.

1. **The attack score:** `scripts/attacks.py`, five attacks by a completely fooled AI. 5 of 5 before, 0 of 5 after.
2. **The risk list:** `docs/security/agent-risk-list.md`, what each agent reads, holds and can do.
3. **The log of refused tries:** `backend/security_log.py`, read with `scripts/show_security_log.py`. D-078.
4. **An approval only a person can give:** `backend/approval.py`, and both websites' approval pages. D-077.
5. **Key files out of a coding agent's reach:** `.claude/settings.json` and `.claude/hooks/protect_secrets.py`. D-079.
6. **What each key may do, and a leak plan:** `docs/security/keys-and-leaks.md`. The app also runs on a database login that owns only its own tables.

## Why

The owner asked for every point of the deck that was not done yet.

## How to reproduce

`python scripts/attacks.py`, `python3 -m pytest -q tests/test_agent_security.py`, `node scripts/check_approval.js` (its first lines say how).

## Still open

Invisible text in a PDF, orders in other wordings and languages, and the switch to the small database login on Supabase.
