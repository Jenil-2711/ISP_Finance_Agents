# Skill test report

Made by `python scripts/test_each_skill.py` on 2026-12-19. Each skill's tests run on their own, in a separate pytest process.

## Summary

| | |
|---|---|
| Skills with code, tested on their own | 42 of 42 pass |
| Skills waiting for the AI model or the interface | 7 (no code yet, so nothing to test) |
| First review findings, tested on their own | 22 of 22 pass |
| Second review findings, tested on their own | 18 of 18 pass |
| Whole test suite | 1150 of 1150 pass |

## Each skill

Tests = test functions linked to the skill in `tests/skill_map.py`. Cases = test cases run (a test with several examples counts each one).

### A. Taking in a loan

| # | Skill | Done by | Tests | Cases passed | Result |
|---|---|---|---|---|---|
| 01 | Read a loan document | AI | — | — | ⏳ waits for the AI model choice (Day 8-10) |
| 02 | Hide personal data | Code | 7 | 15/15 | ✅ pass |
| 03 | Check the loan details | Code | 6 | 20/20 | ✅ pass |
| 04 | Confirm the loan details | Person | — | — | ⏳ waits for the user interface (Day 11) |
| 05 | Work out the loan's rule category | Code | 8 | 8/8 | ✅ pass |
| 06 | Link a floating loan to its benchmark | Code | 3 | 3/3 | ✅ pass |
| 07 | Build the borrower's picture | Code | 3 | 3/3 | ✅ pass |

### B. Planning

| # | Skill | Done by | Tests | Cases passed | Result |
|---|---|---|---|---|---|
| 08 | Calculate the EMI | Code | 4 | 7/7 | ✅ pass |
| 09 | Build the month-by-month schedule | Code | 12 | 12/12 | ✅ pass |
| 10 | Calculate the total cost of a loan | Code | 4 | 8/8 | ✅ pass |
| 11 | Work out the tenure or the loan amount for a chosen EMI | Code | 7 | 13/13 | ✅ pass |
| 12 | Check affordability | Code | 4 | 4/4 | ✅ pass |
| 13 | Compare loan offers on total cost | Code | 4 | 4/4 | ✅ pass |
| 14 | Recommend a loan plan | AI | — | — | ⏳ waits for the AI model choice (Day 8) |

### C. Watching

| # | Skill | Done by | Tests | Cases passed | Result |
|---|---|---|---|---|---|
| 15 | Check whether a benchmark rate has changed | Code | 4 | 4/4 | ✅ pass |
| 16 | Calculate the loan's rate at its next reset | Code | 3 | 3/3 | ✅ pass |
| 17 | Pick up life events | Code | 2 | 2/2 | ✅ pass |
| 18 | Scan for a better deal | Code | 5 | 5/5 | ✅ pass |
| 19 | Raise a refinance alert | AI + Code | 1 | 1/1 | ✅ pass |
| 20 | Give a loan status update | Code | 1 | 1/1 | ✅ pass |

### D. Re-planning after an event

| # | Skill | Done by | Tests | Cases passed | Result |
|---|---|---|---|---|---|
| 21 | Re-plan after a rate change | Code | 8 | 8/8 | ✅ pass |
| 22 | Re-plan after a part-prepayment | Code | 5 | 6/6 | ✅ pass |
| 23 | Compare prepaying with investing | Code | 7 | 7/7 | ✅ pass |
| 24 | Re-plan after income drops | Code | 1 | 1/1 | ✅ pass |
| 25 | Re-plan after income rises | Code | 3 | 3/3 | ✅ pass |
| 26 | Raise the EMI to the minimum needed | Code | 5 | 5/5 | ✅ pass |
| 27 | Calculate moratorium interest | Code | 2 | 2/2 | ✅ pass |
| 28 | Decide which calculations an event needs | AI | — | — | ⏳ waits for the AI model choice (Day 8) |
| 49 | Decide which loan to pay down first | Code | 7 | 7/7 | ✅ pass |

### E. What-if scenarios

| # | Skill | Done by | Tests | Cases passed | Result |
|---|---|---|---|---|---|
| 29 | Set up a scenario set | AI | 1 | 1/1 | ✅ pass |
| 30 | Run every scenario | Code | 4 | 4/4 | ✅ pass |
| 31 | Show scenarios side by side | Code | 3 | 3/3 | ✅ pass |

### F. Refinancing and balance transfer

| # | Skill | Done by | Tests | Cases passed | Result |
|---|---|---|---|---|---|
| 32 | Add up the cost of switching | Code | 3 | 3/3 | ✅ pass |
| 33 | Calculate the monthly saving and break-even month | Code | 2 | 2/2 | ✅ pass |
| 34 | Check that break-even comes well before the loan ends | Code | 2 | 2/2 | ✅ pass |
| 35 | Check repricing with the same lender | Code | 7 | 7/7 | ✅ pass |
| 36 | Recommend switching, staying or negotiating | AI | — | — | ⏳ waits for the AI model choice (Day 8) |

### G. Rule checks

| # | Skill | Done by | Tests | Cases passed | Result |
|---|---|---|---|---|---|
| 37 | Check whether a prepayment or foreclosure charge is allowed | Code | 11 | 21/21 | ✅ pass |
| 38 | Flag a charge or term that breaks the rules | Code | 5 | 5/5 | ✅ pass |

### H. Explaining and deciding

| # | Skill | Done by | Tests | Cases passed | Result |
|---|---|---|---|---|---|
| 39 | Explain the result in plain language | AI | — | — | ⏳ waits for the AI model choice (Day 8) |
| 40 | Check every number in the explanation | Code | 13 | 29/29 | ✅ pass |
| 41 | Ask the person to approve or override | Person | — | — | ⏳ waits for the user interface (Day 11) |
| 42 | Record the decision | Code | 6 | 14/14 | ✅ pass |
| 43 | Save the approved plan as the new baseline | Code | 1 | 1/1 | ✅ pass |

### I. Safety and reliability

| # | Skill | Done by | Tests | Cases passed | Result |
|---|---|---|---|---|---|
| 44 | Check uploads for hidden instructions | Code + AI | 5 | 27/27 | ✅ pass |
| 45 | Stop and hand over to a person | Code | 2 | 2/2 | ✅ pass |
| 46 | Retry a failed step | Code | 3 | 3/3 | ✅ pass |
| 47 | Save a checkpoint | Code | 3 | 3/3 | ✅ pass |
| 48 | Log every step and cap the cost | Code | 4 | 4/4 | ✅ pass |

## Findings of the first independent review

Each finding's tests also run on their own. The second review found five of these only partly fixed; they were completed and their extra tests are included here.

| Finding | What was wrong | Cases passed | Result |
|---|---|---|---|
| H1 | Prepayment ranking near a full payoff | 1/1 | ✅ fixed and tested |
| H2 | Re-planning used contract charges the rules forbid | 2/2 | ✅ fixed and tested |
| H3 | Lock-in taken from the contract, not the rules | 2/2 | ✅ fixed and tested |
| H4 | Wrong rules listed for business loans | 3/3 | ✅ fixed and tested |
| H5 | Personal data reached saved records and logs | 20/20 | ✅ fixed and tested (completed after the second review: N1, N2, N3, N11) |
| M1 | EMI to finish on time was not the smallest | 3/3 | ✅ fixed and tested |
| M2 | An EMI below the interest was accepted | 1/1 | ✅ fixed and tested |
| M3 | Losses on prepaying showed as a fixed -1% | 1/1 | ✅ fixed and tested |
| M4 | Number checker missed per cent, years, lakh, words and mixed kinds | 20/20 | ✅ fixed and tested (completed after the second review: N4) |
| M5 | Hidden-instruction screen missed rewordings | 26/26 | ✅ fixed and tested (completed after the second review: N6) |
| M6 | Loan checks let through dates and lock-ins the engine crashes on | 8/8 | ✅ fixed and tested (completed after the second review: N8) |
| M7 | Two lock-in tests disagreed | 2/2 | ✅ fixed and tested |
| M8 | Prepayment skills ignored the lock-in | 1/1 | ✅ fixed and tested |
| M9 | Run log could corrupt itself | 1/1 | ✅ fixed and tested |
| M10 | Weak tests and untested paths | 26/26 | ✅ fixed and tested (completed after the second review: N12, N14) |
| M11 | Missing skill steps (25, 23, 31) | 3/3 | ✅ fixed and tested |
| L1 | Two percentages rounded half-even | 1/1 | ✅ fixed and tested |
| L2 | Repricing read the wrong date and skipped the R6 condition | 2/2 | ✅ fixed and tested |
| L3 | Negative amounts accepted; fee charged on no loan | 1/1 | ✅ fixed and tested |
| L4 | Checkpoints of one run mixed with another's | 1/1 | ✅ fixed and tested |
| L5 | Bank loan on a reference rate not flagged | 1/1 | ✅ fixed and tested |
| L6 | Fixed bank loans flagged for the benchmark rule | 1/1 | ✅ fixed and tested |

## Findings of the second independent review

| Finding | What was wrong | Cases passed | Result |
|---|---|---|---|
| N1 | Saved records let personal data through in keys and numbers | 4/4 | ✅ fixed and tested |
| N2 | Run log and hand-over saved names | 2/2 | ✅ fixed and tested |
| N3 | GSTIN (holding the PAN) and other formats not masked | 5/5 | ✅ fixed and tested |
| N4 | Number checker passed decimal years, number words, lacs and lost signs | 13/13 | ✅ fixed and tested |
| N5 | Offer scan suggested switching during a lock-in | 1/1 | ✅ fixed and tested |
| N6 | Screen blocked real letters and missed rewordings | 13/13 | ✅ fixed and tested |
| N7 | Rates written with @ were hidden as emails | 5/5 | ✅ fixed and tested |
| N8 | Blank charge fields passed the checks, then crashed the rules | 3/3 | ✅ fixed and tested |
| N9 | A chosen end date or EMI could pass the maximum tenure | 3/3 | ✅ fixed and tested |
| N10 | The savings buffer was ignored without a savings figure | 1/1 | ✅ fixed and tested |
| N11 | Hand-over could fail on personal data | 1/1 | ✅ fixed and tested |
| N12 | Tests that restated the code | 6/6 | ✅ fixed and tested |
| N13 | Rate-change options did not say if affordable | 1/1 | ✅ fixed and tested |
| N14 | Skill map linked tests that never called the skill | 1/1 | ✅ fixed and tested |
| N15 | Tie-break missed a chain of close loans | 1/1 | ✅ fixed and tested |
| N16 | Negative amounts still accepted in places | 3/3 | ✅ fixed and tested |
| N17 | Repricing ignored a lock-in; option named 'raise' when it lowered the EMI | 2/2 | ✅ fixed and tested |
| N18 | Very long text could make the checks slow | 2/2 | ✅ fixed and tested |
