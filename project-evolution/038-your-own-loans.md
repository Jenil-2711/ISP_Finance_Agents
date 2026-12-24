# 038. Your own loans, and a demo of its own

**Date and day:** 24 December 2026, Day 14 (Expo)

## What changed

- **A confirmed letter becomes a loan.** After Confirm, a short form asks what a letter cannot say. The loan then has its portfolio, charts, rules, events and cases, for its owner only.
- **A new account shows nothing of the demo**: no demo borrower, demo case or sample letter. Its home is a sphere of 21 general windows, and each one fills with the person's own detail once their letter, loan or cases have it (D-086).
- **The demo is open to anyone**, from the login page: look around, or take the ten-step tour. Starting a case still needs a sign-in.
- **One flow from the letter to the approval** (D-087): *Add this loan and run the agents* runs every agent in turn, and a line of steps shows who is working.
- The menu's last row (Disclaimer, See the demo, Sign out) is on one line in one size.
- A live trace that lost its server reads the case again and carries on.

## Limits

- The balance comes from the letter's schedule, so a loan with missed or extra payments is refused, not estimated.
- A loan on an unknown lender's own rate (MCLR or a reference rate) needs the rate the person pays today (D-086). After a reset, it is refused unless that rate has been the same since the start.
- Offers are the dataset's made-up ones, and figures are as of 11 December 2026.
- A person cannot yet edit or remove a loan they added.
- Tested with test accounts and the demo model, not with a real Supabase login or live Gemini.

## How to reproduce

`python3 -m pytest -q tests/backend/test_own_loans.py` and `bash 3d-website/tests/run_own_account.sh`
