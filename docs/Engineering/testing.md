# Testing

The rule: **run `python3 -m pytest -q` before saying anything is done** (`CLAUDE.md`). 1,661 tests passed on 23 December 2026. Earlier: 1,296 on 20 December (1,247 before scanned letters); 1,029 on 18 December 2026 (703 before the Scenario agent and the Planner; the independent reviews, the custom what-ifs and the new tool brought the rest; the skill test report still records 702 from 16 December). Tests run offline; the AI model is replaced by a fake client that replays scripted answers.

## Test layers

| Layer | What it checks | Where |
|---|---|---|
| Unit tests | Engine, rules, guards, dataset | `tests/test_*.py` |
| Per-skill runs | Each skill with code passes on its own, in a separate process | `scripts/test_each_skill.py`, `tests/skill_map.py`, report in [skill-test-report.md](../skill-test-report.md) |
| Agent tests | Agents on the fake client (deterministic, offline) | `tests/agents/document_reader/`, `tests/agents/scenario/`, `tests/agents/planner/`, `tests/test_runtime.py` |
| Safety tests | Tool gates, MCP, masking, hidden instructions | `tests/test_tool_safety.py`, `tests/mcp_server/` |
| Independent reviews | A fresh reviewer tries to break each build; every finding gets a test | [docs/reviews/](../reviews/README.md) |
| Sweeps | All tools on every loan and borrower; the Refinance Monitor through the whole app for every borrower | `scripts/sweep_tools.py` (14,959 calls, 0 false refusals); `python -m loanpilot.agents.refinance_monitor.batch_run` (1,483 loans, 0 problems, [batch-run.md](../../Agents/refinance-monitor/reports/batch-run.md)) |
| Edge cases | Every row of the plan's matrix, each tied to a test | [edge-case-matrix.md](../edge-case-matrix.md) |
| Failure drills | A real server broken on purpose: AI down, bad key, `kill -9`, no internet and more | `scripts/failure_drills.py` |
| Attack score | Five attacks by a completely fooled AI, before and after the protections: 5 of 5, then 0 of 5 | `scripts/attacks.py`, `tests/test_agent_security.py` |
| Browser checks | Both websites in Chromium and Firefox | `scripts/check_*.js`, `3d-website/tests/run_check.sh`, `scripts/check_second_browser.py` |
| Live-model checks | To do on Gemini | [progress-tracker.md](../progress-tracker.md) |

## Test files

| File | Tests | Covers |
|---|---|---|
| `test_loan_math.py` | 9 | EMI, one month of amortisation, months to repay, credit bands, dates, seeded random numbers |
| `test_dataset.py` | 26 | Frozen dataset v1: links, dates, rate bounds, simulation, offers, demo cases, checksums, byte-identical regeneration, no personal-looking data |
| `test_letters.py` | 6 | 60 letters, checksums, v1 untouched, every detail stated, Indian number grouping |
| `test_engine_planning.py` | 42 | EMI, schedules, total cost, offers, affordability, profile, tenure solving |
| `test_engine_replanning.py` | 47 | Rate change, prepayment, prepay vs invest, income, scenarios, prioritisation, lock-in, minimum EMI |
| `test_engine_watching.py` | 69 | Loan checks, rule category, masking, benchmark changes, resets, life events, offer scan, switching cost, break-even, margin |
| `test_rules.py` | 30 | R1 to R8, NBFC layers, charges, breaches, same-lender repricing |
| `test_guards_and_reliability.py` | 81 | Number checker, hidden-instruction screen, saved records, retry, hand-over, log, cost cap |
| `test_engine_tools.py` | 48 | The 26 tools: schemas, results, person-only values |
| `test_chartdata.py` | 13 | Chart series agree with the engine |
| `test_runtime.py` | 19 | The agent loop: tools, masking, retries, cost cap, hand-over |
| `test_tool_safety.py` | 98 | Read-only tools, output gates, least power, untrusted text, MCP screening |
| `mcp_server/test_server.py` | 8 | The MCP server and its demo client over a real process |
| `test_role_cards.py` | 16 | Role cards name real tools and skills; the Explainer has no tools |
| `test_skills_and_tool_links.py`, `test_skill_map.py` | 8 + 6 | Skill headers 1 to 49; every skill with code is a tool or has a stated reason; every test maps to a skill |
| `workflow/test_cases.py`, `workflow/test_routing.py` | 21 + 12 | Case state machine; route limits |
| `agents/document_reader/` | 103 + 1 + 18 + 48 | Reader, confirmation, accuracy run, web screen; scanned letters (`test_ocr.py`: the clean-up rules, photos, scanned PDFs, several pages, privacy, hand-overs, the routes) |
| `agents/scenario/` | 51 | Priced options equal the engine's, the person's own what-ifs, stops, guards, personal data |
| `agents/refinance_monitor/` | 56 | The engine's verdict only, the evidence rules, the fee asked for, what changed, guards, stops, Negotiate on made-up results; the batch run over every borrower and what counts as an unexplained Switch (`test_batch_run.py`, D-057) |
| `agents/explainer/` | 127 | Slots filled by code, 20 ways round the number check and 30 round the forbidden phrases, the sentence rules, fixed sentences, hand-over table, DC08 with its real rule note |
| `agents/planner/` | 85 | Only the engine's first choice, reasons in words only, flagged options, income, loan order, route, stops |
| `test_edge_cases.py`, `test_edge_case_matrix.py` | 31 + 2 | The matrix rows no other test covered; the security review's fixes; every test the matrix names exists |
| `news/` | 99 | The news search engine, and the ten findings of its independent review |
| `test_agent_security.py` | 30 | The attack score, the log of refused tries, who may decide, the approval PIN, the key-file guard, the small database login |
| `test_agent_security_2.py`, `agents/document_reader/test_hidden_text.py` | 24 + 28 | Reworded orders in four languages, what a missed one can do, limits for each person, alerts, the lasting run log; text nobody can see, two values for one detail |
| `test_secret_scan.py` | 31 | The secret scanner and a clean repository |
| `test_wireframes.py` | 3 | Every page of the website has a frame in the screen flow; the original plan is kept and labelled |
| `agents/document_reader/test_own_letters.py` | 12 | A letter in another bank's words is shown, nothing found is wrong, the person types in the rest (D-084) |
| `test_repo_map.py`, `test_package.py` | 1 + 1 | The repository map lists every tracked file; the package has a version |

## Test cases with expected answers

### Loan arithmetic (`test_loan_math.py`, `test_engine_planning.py`)

| Case | Expected |
|---|---|
| EMI of ₹1,00,000 at 12% for 12 months | ₹8,884.88 |
| EMI of ₹1,20,000 at 0% for 12 months | ₹10,000.00 |
| ₹25,00,000 at 8.50% for 240 months, repaid at that EMI | 240 months |
| ₹100.00 + ₹1.00 interest, EMI ₹100.50 | Balance 0 (a leftover below ₹1 is cleared), payment ₹101.00 |
| ₹100.50 at 12%, EMI ₹100.00 | Payment ₹100.00, balance ₹1.51 (₹1 or more is kept) |
| EMI at or below the monthly interest | Refused |
| Credit score 750 / 749 / 650 / 649 / 250 | `750_and_above` / `700_749` / `650_699` / `below_650` / error |
| Add 2 months to 5 Nov 2026 | 5 Jan 2027 |
| Seed 42 | First random value 0.6394267984578837 |
| Every loan's schedule | Ends at zero, adds up, matches the stored values for all 1,483 loans |

### Demo cases (engine tests and [demo-cases-results.md](../demo-cases-results.md))

| Case | Expected |
|---|---|
| DC01 (LN00001) | Rate now 9.40%; best switch OF0211 at 8.35%; switching cost ₹49,700; first-month saving ₹3,475.00; break-even month 15 of 241; total saving ₹7,91,344.70; margin check passes |
| DC02 (LN00002) | No candidates: "only 11 months left; refinancing rarely pays this late" |
| DC03 (LN00003) | Prepaying ₹1,00,000 costs a charge of ₹3,966.19 (3.5% plus 18% GST, taken out of the ₹1,00,000); keeping the tenure gives a lower EMI (₹19,347.44) and finishing sooner takes 27 months instead of 33 |
| DC04 (LN00004) | Without a given return the tool refuses. With 8% before tax on ₹3,00,000: months saved 26, interest saved ₹6,65,941.86, prepay value ₹10,54,734.49 against invest value ₹9,85,506.40 |
| DC05 (LN00005) | Rate now 8.45%, EMI ₹31,361.24, 61 EMIs paid, 162 months left at the current rate, 171 projected; next reset 18 Feb 2027 to 8.95% (a change of 0.50) |
| DC06 | OF0211 (teaser, 8.35%) ranks cheapest on total cost (₹79,52,240.79) ahead of OF0120 (₹79,90,287.68), flagged as a teaser |
| DC07 (B0007) | Order of prepayment: LN00009 (personal), then LN00007 (home), then LN00008 (car); the personal loan's charge is 3.5% plus GST and all the money is used, never more |
| DC08 (LN00010) | Allowed part-prepayment and foreclosure charge 0%, no lock-in ("NBFC-ML, sanctioned up to Rs 50 lakh: no charges"); the contract's 3.5% charges and 6-month lock-in are flagged as breaking R5 |

DC05's rate-change options: keeping the EMI gives ₹31,361.24; keeping the end date finishes in 180 − 61 = 119 months; the mix EMI is halfway, rounded up to the paisa; months and total interest fall in the order keep EMI, mix, keep end date.

### Rules (`test_rules.py`, `test_engine_watching.py`)

| Case | Expected |
|---|---|
| Floating loan for personal purpose | No charges, ever |
| Floating business loan before 2026 | Follows the contract (R4); no business loan gets reset rights |
| Floating business loan from 2026 | Public and private banks, NBFC-UL: no charges; small finance banks and NBFC-ML: none up to ₹50 lakh; NBFC-BL: the lender's policy |
| A lender with no recorded NBFC layer | Hands over |
| Bank loan sanctioned from 1 Oct 2019 on MCLR or a reference rate | Flagged (R6) |
| Every NBFC, housing finance company and fintech lender | Has a layer |
| Same-lender repricing without the fee | Stops and asks (never zero) |
| Repricing during a lock-in | Not open |
| Purpose unclear | Asks the person |
| Days 29 to 31 | Refused with a clear message |

### Guards (`test_guards_and_reliability.py`)

| Case | Expected |
|---|---|
| Explanation with exactly the engine's figures | Passes |
| ₹31,361 for ₹31,361.24 | Fails; the unmatched text is "₹31,361" |
| A made-up number, a wrong bare number | Fails |
| Numbers written as words next to a unit | Fails (cannot be checked) |
| Years and lakh that equal the engine's months and rupees | Pass |
| Small prose numbers up to 12 ("option 2") | Ignored |
| Reworded, spaced-out, look-alike-letter and leetspeak attacks | Blocked |
| A normal sanction letter | Not blocked |
| Documents | Wrapped as data between markers |
| Personal data (name, PAN, GSTIN, mobile in any grouping, landline, Aadhaar, account, UPI, email, PIN) | Hidden; loan facts are left alone; long text is fast |
| Records, checkpoints and logs with personal data | Refused or masked; hand-over never fails on personal data |
| Retry | Temporary errors retried with waits 2, 4, 8 s, then hand-over after 3; other errors not retried |
| Budget | Stops at the run and day caps |
| Decisions and baselines | Saved, never edited; a new baseline replaces but keeps the old one |

### Cases and routing (`tests/workflow/`)

| Case | Expected |
|---|---|
| Happy path new to approved | Every step recorded |
| An agent tries to approve, change or reject | Refused |
| Proposal not number-verified | Can only be rejected |
| Change without a shown option or reason; rejection without a reason | Refused |
| A second decision | Refused (final) |
| A forged or tampered saved case | Refused |
| Agent skips the Explainer or number check | Refused |
| Failed number check | Cannot open approval; sends the text back |
| Three tries at the Explainer | Then only hand-over is left |
| Three refused steps | Hand-over |
| Route length | Cannot loop forever (14 steps) |

### Document Reader (`tests/agents/document_reader/`)

| Case | Expected |
|---|---|
| Each of the 60 clean letters | All 16 fields found with citations, matching the dataset loan |
| Letter missing a charge sentence | Field missing, no value, not confirmable |
| Ambiguous sentence | Uncertain with the reason |
| Citation not in the letter, or not showing the value | Never trusted: the field becomes uncertain |
| A real sentence about something else offered for a zero | Never proves the zero |
| Missing amount, rate or tenure | Hand-over |
| Two loans in one file; not a loan; empty; corrupt | Hand-over with a plain reason |
| A scanned letter: a photo, a rough phone photo, a scanned PDF, two photos (D-060) | Read by OCR on this computer, the same rules as a PDF, the screen says it was a scan; no wrong value shown as found; nothing personal sent to the AI |
| A blank, noisy or broken picture; more than 5 pages; a PDF among photos; no OCR engine | Hand-over with a plain reason |
| Hidden instruction in the letter | Never reaches the model |
| The model call | Never receives the name, PAN or account number (the test inspects the call) |
| Names in co-applicant lines and name parts | Hidden; lender names are not mistaken for names |
| Insisting to carry on | Explained, still no calculation |
| Edit | Re-runs the checks, marks "entered by you"; a failed edit restores the old value |
| Non-finite amount (NaN, Infinity) | Never accepted or confirmable |
| Confirm | Refused while anything is missing, unchecked or invalid; recorded with every change and its reason |
| Cancel | Leaves nothing saved; refused after confirm |
| Web screen | HTML in a letter value is escaped; illegal actions return 4xx, never 500; the daily cost cap carries across reads |

Accuracy ([report](../../Agents/document-reader/reports/accuracy-report.md), scripted demo reader): 960 of 960 fields on 60 letters, 600 of 600 money, rate, date and month fields, 307 of 307 difficult letters. This tests the code around the model, not the live AI.

### Tools and MCP (`test_tool_safety.py`, `test_engine_tools.py`, `mcp_server/`)

| Case | Expected |
|---|---|
| Unknown tool, extra or wrong-typed arguments, NaN or infinity | Refused; the function never runs |
| Tool not in the agent's allowed list | Refused |
| A role card with a typo | An error, not a quietly missing tool |
| Impossible result (rate or charge above 36%, negative balance or EMI, more than 1,200 months, over 40,000 characters, not a number) | Refused before the agent sees it |
| Code behind the tools | Never writes a file, calls the network or runs a program |
| MCP server | Offers every read-only tool, each announced as read-only; results screened like our own runtime; the demo client works against a real server process |
| `check_same_lender_repricing` and `compare_prepay_vs_invest` without the person's value | Refused |
| DC05 through MCP | 171 months left |
| DC01 through MCP | OF0211, break-even month 15 |

### Dataset and letters

Checksums of v1 and v1.1 match; regeneration is byte-identical; every effective rate at every date is within the bounds by loan type (49,590 monthly rates checked); loan state matches a fresh simulation; non-teaser offers match the rate table; teasers follow the teaser rule; higher credit scores pay lower spreads; larger loans go to higher incomes; the 8 demo borrowers exist and match [demo-cases.md](../demo-cases.md).

## Independent reviews

| Date | Reviewed | Outcome |
|---|---|---|
| 12 Dec 2026 | Skills, engine, rules, guards | 40 findings in two reviews, all fixed with tests |
| 15 Dec 2026 | Document Reader | 10 findings, all fixed |
| 16 Dec 2026 | Foundations: cases, routing, chart data | 10 findings, all fixed |
| 16 Dec 2026 | MCP server and tool safety | Findings fixed; tests went from 596 to 702 |
| 18 Dec 2026 | Scenario agent (own review, no outside reviewer yet) | Unused code removed; one test placeholder replaced by a real test; tests went from 703 to 734 |
| 18 Dec 2026 | Planner (own review and a mutation check) | Income-drop tests only reached the hand-over branch: rewritten to pin each outcome; every enforcement rule has a test that fails without it; tests went from 734 to 788 |
| 18 Dec 2026 | Explainer: independent review | 2 High findings (loans with a rule-breach note could not be explained; a real figure on the wrong claim) and 8 others, all fixed or stated as limits ([review](../../Agents/explainer/reports/review.md)); 31 enforcement rules broken on purpose are caught; tests went from 902 to 1,029 |
| 18 Dec 2026 | Refinance Monitor: independent review | 9 real findings and 1 extra, all fixed with tests ([review](../../Agents/refinance-monitor/reports/review.md)); 25 enforcement rules broken on purpose are caught; tests went from 851 to 902 |
| 18 Dec 2026 | Scenario agent and Planner: independent reviews | 21 findings, all fixed with tests ([Scenario](../../Agents/scenario/reports/review.md), [Planner](../../Agents/planner/reports/review.md)); 14 of 14 enforcement rules broken on purpose are caught; tests went from 788 to 851 |

## Edge-case matrix for 23 December (planned)

Every row of [plan.md](../plan.md) section 9 is run on 23 Dec: loan data (zero rate, 36% rate, one-month and 30-year tenure, days 29 to 31), rates, income and EMI, prepayment, refinancing, rules, documents, agents (invented number, timeout, loops, cost cap), approval, system (restart mid-run, invalid key, no internet), privacy, and the UI at two sizes.

Severity: **1** wrong number, demo-case crash, privacy leak, a recommendation without approval (blocks release); **2** a demo case works but the explanation or screen is wrong (fix by 20:00 on 23 Dec); **3** cosmetic.

## Known gaps

- No live-model run yet: accuracy and the recorded live checks on the 8 demo cases wait for the live AI.
- No CI or pre-commit hook; `pytest` is the only guard (noted in the Document Reader look-back).
- The 60 sample letters are made up by our own generator; real, redacted letters are still to test.
- Screens 11 and 12 are not pages of their own yet. Screens 1 to 8 and 10 have Python tests for their data, display helpers and case logic, and three browser checks run by hand (`node scripts/check_screens.js`, `node scripts/check_case_screens.js` and `node scripts/check_demo_cases.js`). The eight demo cases are re-run by `tests/demo_cases` and compared with their stored records in `demo-cases/`. Agents 2 to 5, the orchestrator and the backend are tested only on scripted stand-ins, not on the live AI.
