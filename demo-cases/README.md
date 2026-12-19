# Demo cases

The eight demo cases, each run end to end through the real backend and screens (demo model, no AI key). One folder per case; each has a `README.md` (story, what to click, what the engine returned), a `record.json` (what the app saved) and `screens/` (screenshots).

| Case | What it shows | Loan | Ends as | Recommended |
|---|---|---|---|---|
| [DC01](DC01/README.md) | A refinance that clearly pays | LN00001 | waiting for approval | LN00001: Switch |
| [DC02](DC02/README.md) | A refinance that does not pay | LN00002 | waiting for approval | LN00002: Stay |
| [DC03](DC03/README.md) | A fixed-rate loan where prepaying is expensive | LN00003 | waiting for approval | prepay, keep the EMI, finish sooner |
| [DC04](DC04/README.md) | A bonus: prepay or invest | LN00004 | waiting for approval | prepay, keep the EMI, finish sooner |
| [DC05](DC05/README.md) | The tenure stretches after a rate hike | LN00005 | waiting for approval | keep the end date, raise the EMI |
| [DC06](DC06/README.md) | A teaser offer, and why total cost matters | LN00006 | waiting for approval | LN00006: Stay |
| [DC07](DC07/README.md) | Several loans where the order of repayment matters | all three loans | waiting for approval | put the money into LN00009 |
| [DC08](DC08/README.md) | A small-business borrower | LN00010 | waiting for approval | prepay, keep the EMI, finish sooner |

Values only a person can give are written here and are never assumed: the demo person expects 7% a year after tax on any money invested (decision D-053), and names the amount to prepay.

## Run them again

```bash
python3 scripts/build_demo_cases.py          # run all eight and rewrite every README.md and record.json
python3 -m pytest -q tests/demo_cases        # check each case still ends as its record says
node scripts/check_demo_cases.js             # drive each case through the website, check every screen, save the screenshots
```
