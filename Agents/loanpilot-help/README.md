# LoanPilot Help (not an agent)

The help chat inside the website, for signed-in people only (D-073). It answers questions about using LoanPilot and the loan words it uses, from the project's own help guide, can say where the person's own cases stand, and politely refuses anything outside the app. It is **not** one of the five agents: it calls no tool, sees no loan figures and decides nothing.

![The Help panel: an app question answered, a question outside the app refused](screenshots/help-panel.png)

## Where things live

| What | Where |
|---|---|
| The help guide (the only source of answers; edit it to change what Help knows) | `src/loanpilot/help/guide.md` |
| The code: choosing guide sections, the topic gate, the AI call, the checks | `src/loanpilot/help/assistant.py` |
| The endpoints (`GET /api/help`, `POST /api/help`, `POST /api/help/clear`) | `src/loanpilot/backend/app.py` |
| The chat history (table `help_messages`, SQLite and Postgres) | `src/loanpilot/workflow/sqlite_store.py` |
| The button and panel on the website | `3d-website/site/js/help.js` |
| Tests | `tests/help/test_help.py`, `3d-website/tests/test_host_api.py`, `3d-website/tests/check_site.js` (HE0 to HE8) |

## How it works

1. A greeting gets a friendly answer, with no AI call.
2. Personal details (PAN, Aadhaar, phone, account numbers) are masked; text that tries to give the AI orders is refused.
3. **Code** refuses a question with no LoanPilot or loan word ("How do I bake a cake?") before any AI is asked, so it costs nothing.
4. The four guide sections closest to the question, and the state of the person's own cases (no figures), go to Gemini's free tier, which must answer only from them or say REFUSE.
5. Any answer with a number that was not in what the AI was given is replaced by "every number comes from the engine, on its page".
6. In demo mode (no AI key) the closest guide section is the answer, and it says so.

## Rules

- Signed-in people only: the button never shows without a real login, and the backend refuses every help request without one.
- 30 questions a day per person, inside the AI's shared 500 a day. At the AI's daily limit it says it is back after 13:30 India time.
- The chat is the person's own, kept under their account, masked, and each message is deleted 3 months after it was written. Clear history deletes it at once.

## Run it

```bash
python3 -m pytest -q tests/help
```

## Honest limits

- It is grounded in the guide, not trained: a question the guide does not cover gets "I don't know".
- Not yet seen on the live AI from this machine (no key here); with the key on Render, Gemini writes the replies under the same checks.
- It does not give financial advice and never states loan figures.
