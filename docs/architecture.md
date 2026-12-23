# Architecture (version 2, 16 December 2026)

Version 1 was the first draft on Day 1. Version 2 describes what is built, what is next, and the contracts between the parts. Every change is recorded in [`project-evolution/`](../project-evolution/README.md).

## Guiding principle

> The AI reasons, code enforces, humans decide.

| Part | Does | Never does |
|---|---|---|
| **Agents** (AI) | Read, notice, choose which calculation to run, compare results, explain | Arithmetic, applying a rule, or the final decision |
| **Calculation engine and rules** (code) | Every number and every rule check | Guess, or use an assumption that is not stated |
| **Guards** (code) | Hide personal data, screen documents, check every number in an explanation, cap the cost | Trust an agent |
| **Cases** (code) | Hold the state of one event and enforce who may do what | Let an agent approve |
| **The person** | Confirms details, approves, changes or rejects | Nothing happens without them |

## The picture

```mermaid
flowchart LR
  subgraph In[Events]
    L[Letter PDF]:::ev
    R[Rate change]:::ev
    I[Income change]:::ev
    B[Bonus]:::ev
    O[New offer]:::ev
  end
  L --> DR[Document Reader]
  R & I & B & O --> RM[Refinance Monitor]
  DR -->|confirmed loan details| P[(Person confirms)]
  RM -->|what changed| SC[Scenario]
  SC -->|priced options| PL[Planner]
  PL -->|one proposal| EX[Explainer]
  EX -->|explanation, numbers checked| AP[(Person approves, changes or rejects)]
  subgraph Code[Code, never AI]
    ENG[Calculation engine + rules]
    GRD[Guards: mask, screen, verify numbers, cost cap]
    CS[Cases: state machine]
    ST[Store: decisions, baselines, checkpoints]
  end
  DR & RM & SC & PL & EX -. tools only .-> ENG
  DR & RM & SC & PL & EX -. every call passes .-> GRD
  AP --> CS --> ST
  classDef ev fill:#fff7e6,stroke:#e8a33d
```

## What is built and what is next

| Part | Where | Status |
|---|---|---|
| Calculation engine, rules R1 to R8 (R8, GST, on secondary sources only), guards, store, retry, hand-over, cost cap | `src/loanpilot/engine/`, `rules.py`, `guards.py`, `store.py`, `agent.py` | Built, 474+ tests |
| Agent runtime (safe tool-calling loop, fake model client) | `llm.py`, `runtime.py`, `tools.py` | Built |
| 26 tools (24 engine tools + 2 skill tools) | `engine_tools.py`, `service.py` | Built |
| Skill loader | `skills.py` | Built |
| Chart data for the screens | `engine/chartdata.py` | Built |
| Tools as an MCP server, with a demo client | `mcp_server/` | Built |
| Output gates, least-power tool lists from the role cards, screening of untrusted text | `output_gates.py`, `role_cards.py`, `untrusted.py` | Built |
| Case state machine | `workflow/cases.py` | Built |
| **Agent 1: Document Reader** and its screen | `agents/document_reader/` | Built (scripted demo reader; live AI not yet measured) |
| Agents 2 to 5: Refinance Monitor, Scenario, Planner, Explainer | `agents/<name>/` | Built (tested on scripted stand-ins; the live AI is not yet measured) |
| Routing rules (what the agents may choose next) | `workflow/routing.py` | Built |
| Orchestrator (runs the route, approval flow, checkpoint and resume) | `workflow/orchestrator.py` | Built (D-048, D-049) |
| One SQLite file for cases, trace, decisions, baselines, checkpoints, the person's values and spending | `workflow/sqlite_store.py` | Built |
| Backend for all agents, live trace, storage, and the labelled demo model for when no AI key is set | `backend/` (one app, with the Document Reader's routes) | Built |
| Screens 1 to 3 (portfolio, loan detail, event simulator) at `/`, and screen 9 (upload and confirm) at `/upload`; every page lives in one folder | `screens/` | Built (D-050) |
| Screens 4 to 8 (trace, scenarios, refinance, explanation, approval; separate pages with a shared case header, D-052) | `screens/` (`cases.js`, `case-logic.js`) | Built |
| Screen 10 (rules panel at `#/rules/<loan>`) | `screens/app.js`, `GET /api/rules/{loan}` | Built (D-053) |
| Screen 11 (hand-over and error states, on the trace page) and screen 12 (disclaimer and privacy, `#/about`) | `screens/` | Built (D-056) |
| The eight demo cases, run end to end and stored together | `demo-cases/`, `demo_cases.py` | Built (D-053) |
| The news search engine (the Refinance Monitor's "brain"): real news every 15 minutes, numbers checked in code, moves applied by the engine, banners | `news/`, `engine/market_move.py`, `backend/news_routes.py` | Built, tested offline; not yet run against the live sites (D-062) |

## Parts and their contracts

### 1. Tools: the only things an agent can do
Each tool takes IDs and plain numbers, validates them against a strict schema, runs one engine function and returns JSON. 23 engine tools plus `list_skills` and `read_skill`. No tool moves money, applies for, signs or switches a loan. Values only the person can give (the lender's conversion fee, the return they expect from investing) are not tool inputs at all: the tool reads them from what the person told us and refuses until they have given them, so an agent cannot supply a guess, not even zero (ADR 0001).

### 2. Agent runtime
One loop for every agent: mask personal data, screen documents, call the model, run the requested tools, count the cost, retry temporary failures, hand over on any doubt. It emits observer events (below) that the screen shows live.

### 3. The five agents

| Agent | Input | Tools it may use | Output | Ends with |
|---|---|---|---|---|
| Document Reader | one sanction-letter PDF | `record_loan_details` | 16 fields, each with value, citation, status | The borrower's confirmation |
| Refinance Monitor | a rate change, an offer, or a borrower request | benchmark, reset, offers, switching cost, break-even, repricing, alert tools | "what changed" and any candidate switches | Hands the event to Scenario |
| Scenario | the event | scenario and re-planning tools | priced options side by side | Hands results to Planner |
| Planner | the priced options | read-only comparison tools | one recommended option and why | Hands the proposal to Explainer |
| Explainer | the proposal | none (it only writes) | a plain-language explanation | Number check, then the person |

The Planner also chooses the route (section 5). Each agent has a role card (`Agents/<agent>/role-card.md`): what it may and may not do, its tools, its stop conditions. An agent never sees raw data tables, only what tools return.

### 4. Event schema
```json
{ "event_type": "rate_change | income_change | bonus | new_offer | letter_uploaded | borrower_question",
  "borrower_id": "B0005", "loan_id": "LN00005",
  "detail": { "benchmark": "repo", "old_pct": "5.50", "new_pct": "6.00", "effective_date": "2026-12-04" } }
```
`detail` per type: `rate_change` (benchmark, old_pct, new_pct, `effective_date`); `income_change` (`new_monthly_income`); `bonus` (`amount`, available savings); `new_offer` (offer_id; the loan is `loan_id`); `letter_uploaded` (letter reference; read on the upload screen, not by the orchestrator); `borrower_question` (**`topic`**: `refinance` or `loan_order`, set by the screen; optional `text`, masked; `amount` for `loan_order`). A missing or unknown topic ends in a hand-over asking which (D-048).

### 5. Routing: the agents choose, code enforces (decision D-039)

The Planner's routing step (skill 28) chooses which step comes next, through one tool, `choose_next_step`. Code (`workflow/routing.py`) decides whether the choice is allowed:

| After | The agent may choose |
|---|---|
| (start) | the steps that fit the event: letter → Document Reader; rate change or new offer → Monitor; income change or bonus → Monitor or Scenario |
| Monitor | Scenario, Planner, hand-over |
| Scenario | Planner, hand-over |
| Planner | Scenario (more options), Explainer, hand-over |
| Explainer | number check, hand-over |
| number check | Explainer (a number did not match), approval (only if the check passed), hand-over |

What the agent can never do, whatever it chooses: skip the Explainer and the number check; reach the person's approval without a passed number check; repeat a step past its limit (Explainer and number check three times, then hand-over); run past 14 steps; start with a step that does not fit the event. A refused choice is not a crash: the agent is told what is allowed; three refusals hand the case to a person.

Typical routes, fixed per event in the orchestrator (D-049): `rate_change` is Monitor, Scenario, Planner, Explainer, number check, person; `bonus` is Scenario (prepay or invest, with the person's assumed return), Planner, Explainer, number check, person; `income_change` is Scenario, Planner, Explainer, number check, person; a refinance case (`new_offer`, or a question with topic `refinance`) is Monitor, Explainer, number check, person, because the Monitor's verdict (Switch, Stay, Negotiate or Wait) is what gets explained (D-048); a question with topic `loan_order` is Planner, Explainer, number check, person; a letter is Document Reader, then the person's confirmation, on its own screen.

### 6. The case (state machine, `workflow/cases.py`)
`new → analysing → waiting_for_approval → approved | changed | rejected`; any step can become `handed_over` (and resume), or `failed`; `analysing` becomes `paused` when the AI's daily limit runs out, and carries on by itself from its checkpoint when the limit resets (D-066). Rules enforced in code: only a person can decide; a proposal whose numbers did not verify cannot be approved; a change needs a shown option or a reason; a rejection needs a reason; a decision is final.

### 7. Live trace events (what the screen shows as agents work)
Each runtime event is one JSON object: `{ "run_id", "case_id", "kind", ... }` with `kind` one of `model_call`, `tool_call` (tool, arguments), `tool_result` (tool, result), `tool_error`, `blocked` (a hidden instruction was stopped), `answer` (text, cost), plus `case_state` (from, to, by) and `cost` (after every step: `currency` "rupees", `run_total`, `day_total`, `cap_per_run`, `cap_per_day`; real prices and caps, D-055). Sent to the browser as server-sent events. A proposal also saves what screens 5 to 7 show (`scenarios`, `monitor`, `planner`, `paragraph_parts`, `figures`, `tries`). A bonus case also saves `scenarios.comparisons` (prepay or invest, as the engine gave it, with the person's own return) and a which-loan-first decision saves `planner.items[].ranking` (the engine's own order and figures). A hand-over saves `handover` (why it stopped, what is needed, checkpoint) with `needs` (`investment_return`, `conversion_fee`, `event_detail` or `other`), so a page can be reopened later and shows only the engine's own figures.

### 8. Backend endpoints (one FastAPI app)

| Endpoint | Purpose |
|---|---|
| `GET /api/borrowers`, `GET /api/borrowers/{id}` | Portfolio: borrower, loans (each with its rate story: benchmark, spread, next reset), EMI burden, warnings |
| `GET /api/loans/{id}`, `GET /api/loans/{id}/charts` | Loan detail (with the current baseline) and chart data |
| `GET /api/loans/{id}/charts/scenarios`, `GET /api/loans/{id}/charts/refinance/{offer_id}` | The scenario rows and the break-even curve for screens 5 and 6 (added with the backend) |
| `GET /api/cases` | The cases, filtered by borrower or state (added with the backend) |
| `GET /api/benchmark-changes` | The benchmark changes the engine found (newest first, with the loans each reaches), for the event simulator (added with screens 1 to 3) |
| `POST /api/events` | Start a case from an event; it runs in the background and the reply says where to stream it |
| `GET /api/cases/{id}`, `GET /api/cases/{id}/stream` | Case state, and the live trace |
| `POST /api/cases/{id}/decision` | Approve, change or reject: only the person who started the case, with the approval PIN if one is set (`backend/approval.py`, D-077) |
| `POST /api/cases/{id}/resume` | Resume a handed-over case |
| `POST /api/read`, `/api/read-text`, `/api/read-sample/{sample}`, `/api/demo/{kind}` | The Document Reader screen: read a letter (built) |
| `POST /api/{session}/edit`, `check`, `carry-on`, `confirm`, `cancel` | The borrower's confirmation (built) |
| `POST /api/facts/conversion-fee`, `/api/facts/investment-return` | The person gives a value only they can give |
| `GET /api/rules/{loan_id}` | The rules panel (screen 10): the loan's category, what the rules allow, the contract's terms, the contract terms the rules do not allow, and every rule with its verification status |
| `GET /api/health` | Mode (live AI or demo reader) and cost so far |
| `GET /api/news/status`, `GET /api/news/notices`, `POST /api/news/notices/{id}/dismiss` | The news search engine: running, partly paused or paused; the banners for a borrower or loan (D-062) |
| `POST /api/news/check`, `POST /api/news/replay` | Run one news check now (live AI only); replay the recorded news, marked "recorded news" |

### 9. Screens (12)
1 Portfolio · 2 Loan detail · 3 Event simulator · 4 Live agent trace · 5 Scenario comparison · 6 Refinance view · 7 Explanation panel (numbers marked verified, assumptions shown) · 8 Approval bar · 9 Upload and confirm (built) · 10 Rules panel · 11 Hand-over and error states · 12 Disclaimer and privacy note. Wireframes: `docs/wireframes/index.html`.

### 10. Safety and trust rules (enforced in code)
Personal data masked before any model call · uploads, tool results and reported values screened for hidden instructions · an impossible tool result refused before the agent sees it · each agent holds only the tools on its role card · every number in an explanation checked against the engine, and rejected if it does not match exactly · a missing value is never assumed (ADR 0001) · nothing is decided without the person · any failure ends in a visible hand-over, never a guess · a cost cap per run and per day · the switch answer is shown as an estimate to confirm with the bank.

**Added 23 December 2026** ([docs/security/](security/README.md)): every refused request is written in the security log (`backend/security_log.py`, D-078); the attack score (`scripts/attacks.py`) goes from 5 of 5 to 0 of 5.

### 11. Tools, MCP and the gates
The 26 tools are offered through MCP by `mcp_server/` (see [docs/mcp](mcp/README.md)): read-only, announced as such, behind the same gates as our own agents. Each tool has a card with an output line. Gates: inputs are checked against a strict schema; results are checked by `output_gates.py` (an impossible or oversized result is refused); each agent gets only the tools on its role card (`role_cards.py`); text inside tool results and reported values is screened for hidden instructions (`untrusted.py`). `.claude/settings.json` protects the frozen data and `.env`.

### 12. Configuration
`.env` (never committed; `.env.example` lists the names): the API key, model prices and cost caps. With no key the Document Reader runs on its scripted demo reader and the case agents run on the labelled demo model (`backend/demo_model.py`), and `/api/health` and every case say so (D-049). Run the backend with `uvicorn loanpilot.backend.app:app`; the data folder is `LOANPILOT_DATA_DIR` (default `.loanpilot/`, git-ignored).

### 13. Testing
Unit and per-skill tests; agent tests on the fake client (deterministic, offline); end-to-end tests of the eight demo cases; recorded live-model checks (when the live AI is connected); adversarial and failure-drill tests; a clean-install test.

## Decisions made

| Decision | Choice |
|---|---|
| Orchestration | **Agents choose the route inside a route that code enforces** (D-039, 16 Dec). This replaced the default of a fixed pipeline. |
| Live trace transport | Server-sent events (built; a reconnecting browser sends Last-Event-ID and gets only what it missed) |
| Case storage | One local SQLite file for everything (built, D-049) |
| Interface | One page served by the backend, plain JavaScript, no build step (default, not yet questioned) |
| DC06 (teaser comes out cheapest) | Keep dataset v1 frozen; change the story (D-038, 16 Dec) |
| Who builds | Jenil owns all items; Claude builds and tests alongside (D-040, 16 Dec) |
