# Architecture overview

Version 2 of the architecture (16 December 2026). The detailed contracts are in [architecture.md](../architecture.md); this page is the map. Every change is recorded in [project-evolution/](../../project-evolution/README.md).

## Data → calculators → agent → UI

```mermaid
flowchart LR
  subgraph Data[Data, synthetic and frozen]
    D1[data/v1: borrowers, loans, lenders, offers, rates]
    D2[data/v1.1: 60 sample sanction letters]
    D3[RBI repo rate history, real]
  end
  subgraph Code[Code, never AI]
    ENG[Calculation engine<br/>engine/ + loan_math, simulation]
    RUL[Rules R1 to R8<br/>rules.py]
    GRD[Guards: mask, screen, number check, cost cap]
    CS[Cases: state machine + routing]
    ST[Store: decisions, baselines, checkpoints]
    TL[Tools: 26 read-only, gated<br/>tools.py, engine_tools.py, output_gates.py]
  end
  subgraph Agents[Agents, AI]
    DR[Document Reader]
    RM[Refinance Monitor]
    SC[Scenario]
    PL[Planner]
    EX[Explainer]
  end
  D1 & D3 --> ENG
  D2 --> DR
  ENG --> TL
  RUL --> ENG
  TL -. only way in .-> DR & RM & SC & PL & EX
  GRD -. every call passes .-> DR & RM & SC & PL & EX
  DR & RM & SC & PL & EX --> CS
  CS --> UI[Web app: 12 screens]
  UI --> P[(Person decides)]
  P --> CS --> ST
  TL --> MCP[MCP server<br/>same 26 tools]
```

## Layers

| Layer | Where | What it does | Status |
|---|---|---|---|
| Data | `data/v1/`, `data/v1.1/` | One synthetic dataset, frozen with checksums; 60 sample letters | Built |
| Dataset generator | `src/loanpilot/dataset/` | Builds v1 and v1.1 identically every time (standard library, seeded) | Built |
| Calculation engine | `src/loanpilot/engine/`, `loan_math.py`, `simulation.py`, `money.py`, `rates.py` | Every number: EMI, schedule, total cost, offers, re-planning, scenarios, refinancing, watching, status, chart data | Built |
| Rules | `rules.py`, `validation.py` | RBI rules R1 to R8, NBFC layers, loan checks; the engine uses only the charges the rules allow | Built |
| Guards and reliability | `guards.py`, `privacy.py`, `untrusted.py`, `store.py`, `agent.py` | Number checker, hidden-instruction screen, personal-data masking, saved records, retry, hand-over, run log, cost cap | Built |
| Tools | `tools.py`, `engine_tools.py`, `service.py`, `output_gates.py`, `role_cards.py` | 26 read-only tools with strict input schemas, output gates, least-power lists per agent | Built |
| Agent runtime | `runtime.py`, `llm.py` | One safe loop for every agent; real client and a fake client for offline tests | Built |
| Skills | `skills/`, `skills.py` | 49 repeated tasks, one `SKILL.md` each; headers first, full steps on demand | Built |
| Workflow | `workflow/cases.py`, `workflow/routing.py` | Case state machine; agent-chosen route inside enforced limits | Built |
| Agent 1 | `agents/document_reader/` | Reader, confirmation, scripted demo reader, evaluation, confirmation screen | Built |
| Agents 2 to 5 | `agents/<name>/` | Refinance Monitor, Scenario, Planner, Explainer | Built (scripted stand-ins; live AI not yet measured) |
| Orchestrator | `workflow/orchestrator.py` | Runs the route, approval flow, checkpoint and resume | Built |
| Backend | `backend/` (one FastAPI app, with the Document Reader's routes) | Endpoints, live trace, SQLite storage, demo model | Built |
| Screens | `screens/` | Every page of the website in one folder: screens 1 to 3 and 9 built; 4 to 8 and 10 to 12 to build |
| MCP server | `mcp_server/` | The same read-only tools offered over MCP, with a demo client | Built |

## The three safety ideas

1. **The AI never does arithmetic.** Agents reach the engine only through tools; every number in an explanation is checked against the engine and rejected if it does not match exactly.
2. **Code enforces, in one place.** The runtime masks personal data, screens documents and tool results, retries temporary failures, counts the cost and hands over on any doubt, once, for every agent.
3. **The person decides.** The case state machine refuses any decision by an agent, and an unverified proposal can only be rejected.

## Safety and trust rules (enforced in code)

Personal data masked before any model call · uploads, tool results and reported values screened for hidden instructions · an impossible tool result refused before the agent sees it · each agent holds only the tools on its role card · every number in an explanation checked against the engine · a missing value never assumed (ADR 0001) · nothing decided without the person · any failure ends in a visible hand-over, never a guess · a cost cap per run and per day · the switch answer shown as an estimate to confirm with the bank.

## One run, in order

1. An event arrives (or a letter is uploaded) and a **case** starts.
2. The runtime masks personal data, screens any document, and gives the agent only its role-card tools.
3. The agent calls tools; each call is schema-checked, run by the engine, and the result passes the output gates and the hidden-instruction screen.
4. The Planner chooses the next step with `choose_next_step`; the route object accepts only what the table allows.
5. The Explainer's text goes through the number check (up to three tries).
6. The case waits for the person; their decision is recorded and an approved plan is saved as the baseline.
7. Any failure at any point: a checkpoint is saved and the case is handed over.

## Live trace events

Each runtime event is one JSON object `{ run_id, case_id, kind, … }` with `kind` one of `model_call`, `tool_call`, `tool_result`, `tool_error`, `blocked`, `answer`, plus `case_state` (from, to, by). They are sent to the browser as server-sent events.

## Backend endpoints (one FastAPI app)

| Endpoint | Purpose | Status |
|---|---|---|
| `GET /api/borrowers`, `/api/borrowers/{id}` | Portfolio | To build |
| `GET /api/loans/{id}`, `/api/loans/{id}/charts` | Loan detail and chart data | To build |
| `POST /api/events` | Start a case from an event | To build |
| `GET /api/cases/{id}`, `/api/cases/{id}/stream` | Case state and live trace | To build |
| `POST /api/cases/{id}/decision` | Approve, change or reject (person only) | To build |
| `POST /api/cases/{id}/resume` | Resume a handed-over case | To build |
| `POST /api/read`, `/api/read-text`, `/api/read-sample/{sample}`, `/api/demo/{kind}`, `GET /api/samples`, `/api/demos` | Document Reader screen: read a letter | Built |
| `POST /api/{session}/edit`, `check`, `carry-on`, `confirm`, `cancel` | The borrower's confirmation | Built |
| `POST /api/facts/conversion-fee`, `/api/facts/investment-return` | The person gives a value only they can give | To build |
| `GET /api/rules/{loan_id}` | Rules that apply, with each rule's status | To build |
| `GET /api/health` | Mode (live AI or demo reader) and cost so far | To build |

## Configuration

`.env` (never committed; `.env.example` lists names only): `ANTHROPIC_API_KEY`, `LOANPILOT_PRICE_INPUT_PER_MTOK`, `LOANPILOT_PRICE_OUTPUT_PER_MTOK`, `LOANPILOT_COST_CAP_PER_RUN` (example value 2), `LOANPILOT_COST_CAP_PER_DAY` (example value 20), in rupees (the system uses rupees only). With no key the Document Reader runs on its scripted demo reader and says so on screen; every other agent is tested on the fake client until the live AI is connected. `.claude/settings.json` blocks the file tools from editing the frozen data or reading `.env` files, and blocks force-push, hard reset and `rm -rf`.

## Architecture decisions

| Decision | Choice |
|---|---|
| Orchestration | Agents choose the route inside a route that code enforces (D-039). This replaced a fixed pipeline. |
| AI access | Claude API with tool calling (D-032); model names are set in `llm.py` (`MODEL_STRONG` for the Planner and Explainer, `MODEL_FAST` for extraction and classification checks) |
| Live trace transport | Server-sent events (default, not yet questioned) |
| Case storage | A local SQLite file (default, not yet questioned). Today `store.py` keeps decisions, baselines and checkpoints as JSON files and its comment names a later move to Supabase. |
| Interface | One page served by the backend, plain JavaScript, no build step (default, not yet questioned) |
| DC06 | Keep dataset v1 frozen; change the story (D-038) |
| Tools beyond our own | Offered over MCP, read-only only (D-041) |
| Who builds | Jenil owns all items; Claude builds and tests alongside (D-040) |

## Repository layout

```
src/loanpilot/        the package (engine, rules, guards, tools, runtime, agents, workflow, mcp_server, dataset)
tests/                automated tests, mirroring src/
data/                 v1 (frozen) and v1.1 (sample letters)
Agents/               per agent: spec, tickets, prototype, screenshots, reports, role card
docs/                 documentation (this structure) plus the original design documents
skills/               the 49 skills
scripts/              secret scan, per-skill tests, sweeps, reports, screenshot tools
project-evolution/    a numbered entry for every change, and the decisions log
Project-architechture/ two files that describe the whole project for wireframing
```
