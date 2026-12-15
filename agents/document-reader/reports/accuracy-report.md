# Document Reader accuracy report

Measured with the scripted demo reader, so this checks the code around the model: citations, statuses, hand-overs and the engine's checks. Run `python -m loanpilot.agents.document_reader.reader_eval` to regenerate it; run it again with the live AI to measure the AI itself.

| Measure | Result |
|---|---|
| Clean letters read | 60 |
| Fields correct (all 16 per letter) | 960 of 960 (100.0%) |
| Money, rate, date and month fields correct | 600 of 600 (100.0%) |
| Difficult letters handled correctly (ask the person or hand over, never a guess) | 307 of 307 (100.0%) |

Difficult letters: each charge or lock-in sentence removed in turn, the amount removed, a hidden instruction added, two loans in one file, a recipe, and a file that is not a PDF.

## Failures

None.
