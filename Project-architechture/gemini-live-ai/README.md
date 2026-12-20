# Live AI on Google Gemini's free tier

**Date:** 20 December 2026 · **Decision:** D-061 in the [decisions log](../../project-evolution/decisions.md) (moves the live mode away from D-032, Claude models) · **Status:** built, tested offline, and **smoke-tested live on the team's Mac** (one live call and DC01, 20 Dec 2026, reported by the team) · **Test it yourself:** [TESTING-GUIDE.md](TESTING-GUIDE.md)

We have no money for a Claude key, so the live AI is **Google Gemini's free tier**, model `gemini-3.5-flash-lite`. The **demo model stays the default and the fallback**, and the Claude connection is kept, unchanged, for later.

## In simple words

- The agents never talk to a company's AI directly. They talk to one small "socket" (`LLMClient`). We built a **Gemini plug** for that socket, so **no agent changed**.
- One setting chooses the AI: `LOANPILOT_PROVIDER` = `demo` (the default), `gemini` or `anthropic`.
- If Gemini can't be used **at the start of a case** (no internet, key refused, today's free requests used up), that case runs on the **demo model** and the screen says why. If Gemini fails **halfway through a case**, the case is handed to a person: two AIs are never mixed in one case.
- The free tier limits **requests**, not money. The app waits so it never sends more than 10 a minute, counts the day's requests (shown as "AI requests today: N of 500"), and stops before the day's limit.
- **Price: 0 rupees.** The cost caps stay.
- **Privacy:** Google may use free-tier content to improve its products. Masking stays on (names, PAN, account numbers are hidden before anything is sent), and we never send real borrower letters.
- Every number still comes from the calculation engine, and every check still runs, whichever AI answers.

## How it fits together

```
agents (Document Reader, Monitor, Scenario, Planner, Explainer)  ->  AgentRuntime  ->  LLMClient (the socket)
                                                                                     |-- DemoModel / FakeClient  (default, fallback)
                                                                                     |-- FallbackClient --> GeminiClient (free tier)
                                                                                     |                 \-> demo model if the first call fails
                                                                                     \-- AnthropicClient (kept, unchanged)
```

| File | What it does |
|---|---|
| `src/loanpilot/gemini.py` | The Gemini plug: our messages and tools in Gemini's format (`functionDeclarations` with `parametersJsonSchema`; results as `functionResponse` with `output` or `error`), Gemini's answer back as our `LLMResponse`; the request pacer, the daily counter, error handling |
| `src/loanpilot/providers.py` | The setting (`choose`), the price (0 for Gemini), and `FallbackClient` (the demo fallback and the "switched off for today" breaker) |
| `src/loanpilot/llm.py` | `LLMResponse.provider_turn`: Gemini's own turn kept so it can go back unchanged; `MAX_TOKENS` = 16,000 for any model |
| `src/loanpilot/runtime.py` | A refusal or a cut-off answer hands over, for any model; the run log names the model that really answered |
| `src/loanpilot/backend/app.py`, `workflow/orchestrator.py` | The website picks the AI from the setting, records which AI answered each case (and why it fell back), and shows the day's requests in the health check and the cost box |
| `src/loanpilot/agents/document_reader/webapp.py` | The Document Reader's screen uses the same setting and fallback, and says which AI read the letter |
| `src/loanpilot/screens/cases.js`, `shell.js`, `style.css`, `confirm.html` | "Live AI: Gemini" or "Demo mode (Gemini unavailable)" on each case, "AI requests today: N of 500" in the cost box and the footer |
| `tests/test_gemini.py` | 40 tests with a fake Gemini (no key, no internet) |
| `.env.example` | The setting names (never values) |

## The rule Gemini needs (like Claude's thinking blocks)

During tool calling, Gemini's earlier turns must go back **exactly as they came**, including the `thoughtSignature` on its parts. The plug keeps each Gemini turn whole (`provider_turn`) and sends it back unchanged; it never rebuilds it. (Checked in Google's official SDK, `googleapis/python-genai`, because Google's docs site could not be reached from the build machine.)

## Errors and limits

| What happens | What the app does |
|---|---|
| Too many requests this minute (429), Gemini busy or failing (500, 503, 504) | Waits as Gemini asks (at most a minute), tries once more; then the runtime retries; then hands over |
| Today's free requests used up (429 for the daily quota, or our own count reaches the limit) | Stops at once; this and later cases run on the demo model until the day turns (we believe midnight Pacific time: check AI Studio) |
| Key refused, model not found | The case runs on the demo model and says why; later cases too, until a restart |
| A safety stop or a blocked prompt | Hands over, never takes an empty answer as one |
| Answer cut off (MAX_TOKENS) | Hands over |
| A malformed tool call | Tried again |

## Settings

| Name | Meaning | Default |
|---|---|---|
| `LOANPILOT_PROVIDER` | `demo`, `gemini` or `anthropic` (an `ANTHROPIC_API_KEY` alone, with no setting, still means Claude, as before) | `demo` |
| `GEMINI_API_KEY` | The free key from Google AI Studio. Never commit it, never paste it in chat | none |
| `LOANPILOT_GEMINI_MODEL` | The model (names change, so it is a setting). Do not use `gemini-3.8-flash` or `gemini-3.6-flash`: their free limit is about 20 requests a day | `gemini-3.5-flash-lite` |
| `LOANPILOT_GEMINI_RPM`, `LOANPILOT_GEMINI_REQUESTS_PER_DAY` | The limits the app keeps to (third-party figures; check AI Studio) | 10, 500 |
| `LOANPILOT_GEMINI_API_VERSION` | Gemini API version | `v1beta` |

## Run it on your own computer

The full step-by-step guide for Mac, Windows and Linux, with what to check and what to do when something goes wrong, is [TESTING-GUIDE.md](TESTING-GUIDE.md). The short version, on a Mac:

```bash
cd ~/ISP_Finance_Agents
git fetch origin && git checkout claude/vibrant-sagan-nl2by1 && git pull
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev,web,mcp]"          # add ,ocr on Python 3.13 or older (the OCR engine has no Python 3.15 version yet)
export LOANPILOT_PROVIDER=gemini
read -s GEMINI_API_KEY && export GEMINI_API_KEY      # paste the key, press Enter: not shown, not saved in history
python3 -c "from loanpilot.gemini import GeminiClient; print(GeminiClient().complete(system='Reply with one word.', messages=[{'role':'user','content':'Say OK'}], tools=[]).text)"
uvicorn loanpilot.backend.app:app --port 8000
```

Then open http://localhost:8000, pick **B0001 · DC01**, go to **Events** and start **"Should I switch lenders?"**. A case may take about a minute: the app waits to stay under 10 requests a minute. The settings last only for that terminal window.

## Tested so far (offline)

- 40 new tests with a fake Gemini: the format both ways (the signed turn sent back unchanged), every error, the pacer, the daily counter (warning from 80%, a new day starts again), the setting, the fallback (first call fails, the day's limit, a refused key, never a mid-case swap), a whole tool call through the runtime, and the website on Gemini falling back to the demo model without ever showing the key.
- All 1,339 tests pass; the secret scan is clean. A call from the build machine with a fake key reached Gemini and was refused as expected ("key not valid").

## Next (in this order; stop and report after the smoke test)

1. ~~Smoke test: one live call, then DC01 live~~: done on the team's Mac on 20 Dec 2026 (reported working by the team).
2. All 8 demo cases live; compare the Planner, Monitor and Explainer with the engine's figures; a report.
3. The Document Reader accuracy report live: a few letters first, then all 60 over two days (to stay under 500 requests a day).
4. Real token use per case, and anything that needs changing.

## Honest labels

Every result from these runs is **"tested on Gemini Flash-Lite, not Claude"**. The Claude-specific gates are **not** passed by them. The Claude-only thinking-block fix stays parked, outside the repository, until a Claude key exists.
