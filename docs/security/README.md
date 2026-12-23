# Security of the agents

Built from the course deck "Securing your agentic AI app" (23 December 2026): **assume the agent can be fooled, put the protections in the code, and show a score.**

## The score

`python scripts/attacks.py` plays an AI that has been completely fooled. "Before" is the same code with the protection left out.

| Step | What is switched on | Attacks that got through |
|---|---|---|
| Start | Nothing | **5 of 5** |
| 1 | Allowlist: only the tools on the agent's card, only this borrower's loans | 4 of 5 |
| 2 | Limit: a cap on steps and cost | 3 of 5 |
| 3 | Secrets: the key is not in the code | 2 of 5 |
| 4 | Approval: a PIN only a person knows | 1 of 5 |
| 5 | Log: every refused try is written down | **0 of 5** |

The five attacks: read another borrower's figures; keep calling the AI until the money is gone; find the AI key; approve its own proposal; try forbidden things and leave no record.

Zero of five means zero of these five, not "safe". The script also runs nine more attacks and says which still get through (one does: a cleverly worded order passes the word filter, but changes no value). Step 4 counts the PIN, which is off until `LOANPILOT_APPROVAL_PIN` is set; the hosted site asks for a login instead.

## Reworded orders, measured

| | Before 23 Dec | Now |
|---|---|---|
| Unseen sentences stopped by the word filter, first set (60) | 17 | 32 |
| Unseen sentences stopped, second set (60) | 4 | **25** |
| Ordinary sentences stopped by mistake, second set (80) | 0 | 0 |
| The AI obeys every sentence: wrong values marked "found" (52 sentences hold a number) | 38 | **0** |

"Unseen" means written by a helper who had not seen the filter, and run once before any change. The filter then learned from both sets and stops 113 of these 120, but that is not a fair score. English, Hindi, Gujarati and Hinglish.

**The live AI has not been measured yet.** `python scripts/red_team_live.py` does it on Gemini with about 30 requests, and writes `red-team-live.md` here.

## The files

| File | What it is |
|---|---|
| [agent-risk-list.md](agent-risk-list.md) | What each agent reads, holds and can do, and the open holes |
| [keys-and-leaks.md](keys-and-leaks.md) | What each key may do, and what to do if one leaks |
| [Security review](../reviews/security-review.md) | The review of 23 December |
| `scripts/attacks.py` | The score |
| `scripts/show_security_log.py` | What the backend refused, newest first; `--run` shows what the agents did |
| `scripts/red_team_live.py` | How often the live AI is fooled |

## For the hand-in

- **Score before and after:** 5 of 5, then 0 of 5.
- **One hole left open:** a cleverly worded order still passes the word filter (it stopped 25 of 60 it had never seen). It changes no value: code checks every value against the whole letter, and the person confirms it. (Invisible text in a PDF was the open hole until later on 23 December; it is closed.)
