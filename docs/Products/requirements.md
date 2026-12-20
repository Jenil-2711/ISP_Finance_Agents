# Requirements

Status key: **Built** (exists and is tested) · **To build** (planned, not started). Status is as of 20 December 2026, from the [progress tracker](../progress-tracker.md).

## Must have

### Understanding the loan
| Requirement | Status |
|---|---|
| Read a sanction-letter PDF and report 16 loan details, each with the exact sentence it came from and a status (found, uncertain, missing) | Built (scripted demo reader) |
| Hide name, PAN, account numbers and other personal data before any AI sees the text | Built |
| Stop and ask when a value is missing; never assume it, not even zero (ADR 0001) | Built |
| The borrower checks, edits and confirms; nothing is calculated until they do | Built |
| Calculate EMI, schedule, total cost and loan status with exact decimal arithmetic | Built |

### Planning and re-planning
| Requirement | Status |
|---|---|
| Compare offers by total cost, flagging teaser offers | Built (engine) |
| Show EMI against tenure and the total-interest trade-off | Built (engine, chart data) |
| Re-plan after a rate change, part-prepayment, income drop or income rise | Built (engine) |
| Compare prepaying with investing, using a return the person gives | Built (engine) |
| Rank which loan to pay down first by yearly return after charges | Built (engine) |
| Run the standard what-if scenario set and compare side by side | Built (engine) |

### Refinancing
| Requirement | Status |
|---|---|
| Calculate switching cost (processing fee, allowed foreclosure charge, other charges, 18% GST) | Built |
| Calculate break-even month and apply the margin check | Built |
| Give one verdict: Switch, Stay, Negotiate or Wait | Built (Refinance Monitor); shown as an estimate right under the verdict (D-056) |
| Alert when break-even is crossed; repeat a declined alert only if the saving grew by more than 20% | Built (code and the Refinance Monitor's tool) |
| Apply the RBI rules R1 to R8; never apply a charge the rules forbid | Built |

### Trust and safety
| Requirement | Status |
|---|---|
| Every number in an explanation is checked against the engine; a mismatch is rejected | Built (number checker and Explainer) |
| Only a person approves, changes or rejects; an unverified proposal can only be rejected | Built (case state machine) |
| Agents choose the route inside limits that code enforces | Built (routing rules and the orchestrator, on scripted stand-ins) |
| Hidden instructions in uploads, tool results and reported values are stopped | Built |
| Every failure ends in a visible hand-over with a saved checkpoint | Built (orchestrator, shown on the trace page) |
| A cost cap per run and per day | Built: ₹50 a case and ₹500 a day, at real prices (D-055) |
| Disclaimer and privacy note on every page | Built: a short note in every footer, and the full note on its own page (screen 12, D-056) |

### Interface
| Requirement | Status |
|---|---|
| Upload a letter and confirm the details (screen 9) | Built |
| Screens 1 to 8 and 10 to 12 (portfolio, loan detail, event simulator, live trace, scenarios, refinance view, explanation, approval, rules panel, hand-over states, disclaimer) | Built (hand-over states on the trace page; disclaimer page at `#/about`, D-056) |
| Backend for all agents with a live stream of steps | Built |

### Proof
| Requirement | Status |
|---|---|
| All 8 demo cases work end to end | Built, on the demo model (`demo-cases/`); the Monitor batch over all 1,000 borrowers is clean (D-057) |
| Dataset v1 and v1.1 checksums match; tests pass | Built |

## Nice to have

Candidate features for 23 December, only if every condition in [plan.md](../plan.md) section 9 holds (whole edge-case matrix run, no open severity-1 or 2 bugs, before 15:00, time-boxed to 2 hours, tested, switchable off), in priority order:

1. Downloadable PDF report of a decision, with numbers and assumptions.
2. What-if sliders (rate, tenure, prepayment amount) with live engine results.
3. Whole-portfolio view with a combined prepayment order across a borrower's loans.
4. Explanations in Hindi and Gujarati, still checked by the number checker.

Also listed after the Expo: real lender data and an employer pilot.

## Not doing

- Applying for, approving or moving any loan.
- Live bank rates; real customer data.
- Personalised financial, tax or legal advice.
- Tax benefits on loan interest (not modelled in version 1).
- Loans from before 1 April 2016 (base-rate system).
- Handwritten letters, key facts statements and loan statements, several different papers at once. (Scanned letters, photos and scanned PDFs, are read since 20 Dec: D-060.)
- SMS or email notifications (the news search engine shows an in-app banner; SMS comes after the Expo, D-065).
- Servers that act in the world (browser-driving, payment or trading MCP servers), because they would break the principle (D-041).
- Employer billing (the Roast Room verdict advised against building it yet).

## Fixed limits to state honestly

- Synthetic data only; no live lender rates. The news search engine applies real news to the made-up loans: the news is real, the loans are not (D-062).
- GST at 18% rests on secondary sources until an official notice is checked (R8).
- The NBFC layers for the made-up lenders are the group's proposal (D-025).
- Dates are limited to days 1 to 28 of a month (D-030).
- Floating rates are held at today's benchmark in all forecasts.
- Accuracy of the Document Reader was measured with a scripted stand-in, not the live AI.
