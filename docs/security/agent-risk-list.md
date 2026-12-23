# What each agent reads, holds and can do

An agent is risky when it has all three: it reads strangers' text, it holds private data, and it can act (the "lethal trifecta", Simon Willison, 16 June 2025). We assume every agent can be fooled, and ask: **what could it do then?**

| Agent | Reads strangers' text? | Holds private data? | What it can do | If it is fooled |
|---|---|---|---|---|
| **Document Reader** | **Yes**: an uploaded letter | One letter, with the names, PAN and account numbers it can recognise hidden first | Report 16 loan details | It can report a wrong value. Code checks the proof sentence; the person confirms every letter. A letter with text nobody can see is never read, and a letter that gives two values proves neither |
| **Refinance Monitor** | Only the question typed with a case | One borrower's loans, by ID | Read-only tools; record the verdict the engine gives | A verdict the engine does not give is refused |
| **News check** (part of the Monitor) | **Yes**: news sites | Nothing private | Report numbers with their sentence | A false sentence on a real news page can open a case; the person still decides. It opens listed sites only, redirects included |
| **Scenario** | Only the question typed with a case | One borrower's loans, by ID | Read-only tools; price options | Amounts the person did not give are refused |
| **Planner** | Only the question typed with a case | One borrower's loans, by ID | Read-only tools; record the engine's first choice; choose the next step | Any other choice is refused |
| **Explainer** | No | The figures of one case | Write sentences. No tools at all | An invented figure is refused three times, then the case is handed over |
| **LoanPilot Help** (not one of the five agents) | The signed-in person's question | The states of that person's own cases, no figures | Answer from the help guide. No tools | A number it was not given is never shown |

**No agent has all three.** Whatever they read or hold, none can act in the world: nothing here can pay, send, delete, apply for a loan or approve.

## The five protections

| Protection | In LoanPilot | Where |
|---|---|---|
| Allowlist | Only the tools on the agent's role card; only this borrower's loans; only 29 listed news sources | `role_cards.py`, `agents/common.py`, `news/sources.json` |
| Limit | Steps, cost per case and per day, AI requests per day, amounts, upload size; 25 cases and 25 letters a day for each person | `runtime.py`, `agent.py`, `gemini.py`, `orchestrator.py`, `backend/limits.py` |
| Secrets | Keys only in the environment, never in the code, a prompt, a log or an answer | `providers.py`, `scripts/secret_scan.py`, [keys-and-leaks.md](keys-and-leaks.md) |
| Approval | Only the person who started a case decides it; an optional PIN; who decided is recorded | `backend/approval.py` |
| Log | Every tool call on the case's trace; every refused request in the security log; an alert when attacks repeat; the run log kept in the database on the hosted site | `workflow/sqlite_store.py`, `backend/security_log.py`, `alerts.py`, `durable_log.py` |

## Open holes, said plainly

1. **Cleverly worded orders** pass the word filter. On 60 sentences nobody had tuned it for, it stopped 25. What limits the damage is the code behind it: when the AI obeyed all 120 test sentences, no wrong value was marked "found" (it was 38 before 23 December).
2. **A value the letter never states** can still be planted in plain sight, because nothing contradicts it. The person sees the sentence and confirms it.
3. **The approval PIN is off by default** on a laptop. Set `LOANPILOT_APPROVAL_PIN` to switch it on.
4. **A case the news engine opened** has no starter, so any signed-in person can decide it. Who it was is recorded.
5. **Cases can be read by anyone** who has the site's address. The borrowers are made up.
6. **Text hidden under a picture**, or coloured like a coloured background, is not found.

Run `python scripts/attacks.py` to see the score.
