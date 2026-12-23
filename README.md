# LoanPilot

**An AI agent that plans your loan, re-plans it when life changes, and tells you when switching lenders really saves money.**

Team project for **Reimagining Finance with Agentic AI**, Ahmedabad University (Professor Arun Gupta). Final demo at the Expo on 24 December 2026.

## The problem

Most borrowers know their EMI but not the true cost of their loan. When something changes (the interest rate moves, income rises, a bonus arrives, or another bank offers a lower rate), they have to answer hard questions on their own:

- Which loan offer is really the cheapest over its whole life?
- Should I take a longer tenure for a smaller EMI, or the other way round?
- Should I use my bonus to prepay the loan, or invest it?
- Does moving my loan to another lender still save money after processing fees and foreclosure charges?

LoanPilot answers these questions with exact, tested calculations and explains the answer in plain words. The borrower makes the final decision.

## What LoanPilot does

LoanPilot combines two ideas into one engine:

1. **Dynamic Loan Planner** for home, car, education, personal and small-business loans
   - Compares loan options by total cost, not just by EMI
   - Models EMI against tenure
   - Re-plans when the interest rate changes, income changes or a bonus arrives (prepay vs invest)
2. **Refinancing and Balance-Transfer Agent**
   - Compares the current loan with market rates
   - Calculates whether switching saves money after processing fees, foreclosure charges and other switching costs
   - Alerts the borrower when the break-even point is crossed

## Core principle

> The AI reasons, code enforces, humans decide.

- **AI agent:** reads loan documents, notices changes, compares options, proposes a plan and explains it, citing the numbers it used
- **Code:** does every calculation (EMI, amortisation, total cost, break-even) and applies the rules
- **Person:** approves or rejects every decision to prepay, invest or switch lenders

## Data

LoanPilot uses one synthetic dataset for the whole project, because real loan data is confidential and cannot be obtained.

- Borrowers, loans, lenders, spreads, fees and offers are all made up, and borrowers are identified by ID only.
- The only real data is the public RBI repo rate history. A floating loan's rate is that benchmark plus its own made-up spread.
- Dataset v1 is in [`data/v1/`](data/v1/): 1,000 borrowers, 1,483 loans, 16 lenders and 216 offers on 11 December 2026.
- It is generated once from a fixed seed and frozen, with checksums so it cannot change by accident. 36 tests check it.
- There is no live feed of bank loan rates. The Refinance Monitor's **news search engine** reads real RBI, bank and newspaper news every 15 minutes, checks every number in code and has the engine apply it to the made-up loans: the news is real, the loans are not ([D-062](Agents/refinance-monitor/news-search-engine/README.md)).

Full details: [data dictionary](docs/data-dictionary.md) and [demo cases](docs/demo-cases.md).

## Repository layout

```
README.md               this file
LICENSE                 MIT licence
pyproject.toml          Python project settings
src/loanpilot/          the LoanPilot Python package (engine, rules, guards, agents)
  agents/<agent>/       the code of each agent (agent 1: document_reader)
  workflow/             cases (one event, one human decision) and the agents' route
  mcp_server/           the tools offered through MCP
tests/                  automated tests (tests/agents/<agent>/ for each agent)
data/                   made-up sample data (v1: loans and rates; v1.1: 60 sample sanction letters)
Agents/                 one folder per agent: spec, tickets, prototype, screenshots, reports, Roast Room
docs/                   problem statement, architecture, rules, plan and tracker; docs/adr/ holds decision records
scripts/                helper scripts (per-skill tests, screenshots, secret scan)
.claude/settings.json   project permissions (frozen data, .env, force-push)
skills/                 the 49 repeated tasks the agents use (one SKILL.md each)
GLOSSARY.md             what our words mean
project-evolution/      a record of every upgrade and change, in order
rulebook/               the master rule book the AI and the agents must follow (written; implementation later)
```

## Documents

The documentation is organised in six folders under [`docs/`](docs/):

- **Products:** [vision](docs/Products/vision.md), [research](docs/Products/research.md), [requirements](docs/Products/requirements.md)
- **Design:** [user flow](docs/Design/user-flow.md), [screens](docs/Design/screens.md), [agent responses](docs/Design/agent-responses.md)
- **Architecture:** [overview](docs/Architecture/overview.md), [agents](docs/Architecture/agents.md), [data model](docs/Architecture/data-model.md)
- **Engineering:** [setup](docs/Engineering/setup.md), [calculations](docs/Engineering/calculations.md), [synthetic data](docs/Engineering/synthetic-data.md), [testing](docs/Engineering/testing.md)
- **Planning:** [roadmap](docs/Planning/roadmap.md), [tasks](docs/Planning/tasks.md), [Expo demo](docs/Planning/expo-demo.md), [demo script](docs/Planning/demo-script.md), [Q&A sheet](docs/Planning/qa-sheet.md), [known bugs](docs/known-bugs.md)
- **Expo material:** [slides](presentation/LoanPilot_Expo_Presentation.pptx) ([PDF](presentation/LoanPilot_Expo_Presentation.pdf)) and the printable [one-pager](presentation/one-pager/LoanPilot-one-pager.pdf)
- **Security:** [the attack score, the risk list and the key plan](docs/security/README.md)
- **Decisions:** [001 loan lifecycle agent](docs/decisions/001-loan-lifecycle-agent.md), [002 synthetic data only](docs/decisions/002-synthetic-data-only.md), [003 one fixed dataset](docs/decisions/003-one-fixed-dataset.md)

Detailed source documents:

- [Problem statement](docs/problem-statement.md)
- [Architecture](docs/architecture.md)
- [Formulas, assumptions and rules](docs/assumptions-and-rules.md)
- [Data dictionary](docs/data-dictionary.md)
- [Demo cases](docs/demo-cases.md)
- [Plan from Day 1 to Day 14](docs/plan.md)
- [LoanPilot as an MCP server](docs/mcp/README.md): how to connect, the server card, before and after
- [Product description for wireframes](Project-architechture/intermediate-wireframe-source.md): users, agents, journeys, all 12 screens with their data and states, rules, demo cases and status in one file
- [Repository structure](Project-architechture/intermediate-repo-structure.md): a mirror of every file in the repository, with a one-line summary each
- [Architecture v2](docs/architecture.md) and [wireframes](docs/wireframes/index.html)
- [Agents](Agents/README.md) and [Agent 1: Document Reader](Agents/document-reader/README.md)
- [Glossary](GLOSSARY.md) and [decision records](docs/adr/)
- [Progress tracker](docs/progress-tracker.md)
- [Agent skills](skills/README.md)
- [Project evolution](project-evolution/README.md)
- [Decisions log](project-evolution/decisions.md)

## Status

Day 1: idea chosen, repository set up, and synthetic dataset v1 designed, generated and tested. The loan simulation used to build the dataset is in place; the planning engine and the agents have not been built yet.

Day 2: the 49 repeated tasks the agents will use are written down as skills in [`skills/`](skills/README.md), and 42 of them have working, tested code: the calculation engine, rule checks (verified against RBI), guards and reliability. Each skill is also tested on its own ([skill test report](docs/skill-test-report.md)). The AI agents and the user interface are next.

Day 5: the first agent, the **Document Reader**, was built with the spec-driven procedure (grill, prototype, spec, tickets, build, review, look back): it reads a sanction-letter PDF, shows 16 loan details with proof from the paper, and stops and asks when anything is missing. It runs on a scripted demo reader until the live AI is connected. See [Agents/document-reader](Agents/document-reader/README.md). The Roast Room verdict on how to build it so that it sells is in [Agents/document-reader/roast-room](Agents/document-reader/roast-room/README.md).

Day 6: foundations for the other agents (the case state machine where only a person decides, agent-chosen routing inside code-enforced limits, chart data), the read-only tools offered through an MCP server (25 that day, 26 since 18 Dec), and safety layers (output gates, hidden-instruction screening, least-power tool access). 702 tests. See [docs/mcp](docs/mcp/README.md), [demo cases results](docs/demo-cases-results.md), [independent reviews](docs/reviews/README.md) and [how the project follows the course](docs/course-map.md).

Days 8 to 10 (18 to 20 Dec): the other four agents (Refinance Monitor, Scenario, Planner, Explainer), the orchestrator with human approval, checkpoints and hand-over, the backend and all 12 screens. The eight demo cases run end to end in the app, and the Monitor batch over all 1,483 loans is clean. The live AI is Google Gemini's free tier, with a labelled demo model as the default and fallback (D-061). Scanned letters are read by OCR (D-060), and the Refinance Monitor's news search engine reads real rate news (D-062). 1,359 tests passed that day.

Days 11 to 13 (21 to 23 Dec): the 3D website with sign-in and LoanPilot Help, live Gemini on the hosted backend, then hardening: an [edge-case matrix](docs/edge-case-matrix.md) with failure drills, a [security review](docs/reviews/security-review.md) and an independent [review of the news engine](docs/reviews/news-search-engine-review.md), all findings fixed. 1,646 tests pass. What is left: the live-AI runs, the rehearsals and the Expo; see the [progress tracker](docs/progress-tracker.md) and the [known bugs](docs/known-bugs.md).

## Getting started

Requires Python 3.11 or later.

```bash
git clone https://github.com/Jenil-2711/ISP_Finance_Agents.git
cd ISP_Finance_Agents
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev,web,mcp,ocr]"
pytest
```

(The OCR engine for scanned letters needs Python 3.13 or older; on a newer Python, install with `".[dev,web,mcp]"`.)

To run the backend (one app for all the agents). With no live AI set it runs on a clearly labelled demo model. The live AI is **Google Gemini's free tier** (D-061): to test it on your laptop, follow [Project-architechture/gemini-live-ai/TESTING-GUIDE.md](Project-architechture/gemini-live-ai/TESTING-GUIDE.md).

```bash
uvicorn loanpilot.backend.app:app
```

Then open `http://127.0.0.1:8000/` for the website (portfolio, loan detail and the event simulator), `http://127.0.0.1:8000/upload` for the Document Reader screen, and `http://127.0.0.1:8000/docs` for the API. Local data goes in `.loanpilot/` (git-ignored); set `LOANPILOT_DATA_DIR` to change it.

To rebuild the dataset (it comes out identical every time):

```bash
python -m loanpilot.dataset.generate
```

## Members of the Team

- Jenil Charadva ([@Jenil-2711](https://github.com/Jenil-2711))
- Jay Patel ([@JaY03100](https://github.com/JaY03100))

## Data and security

This project uses only made-up, public or professor-provided data. No passwords, API keys or real customer data are stored in this repository.

## Disclaimer

LoanPilot is an educational project. It is not financial advice. Check every decision with your lender and a qualified adviser.

## License

[MIT](LICENSE)
