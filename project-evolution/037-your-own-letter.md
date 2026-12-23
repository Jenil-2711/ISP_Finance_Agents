# 037. A person's own letter is shown, not refused

**Date and day:** 23 December 2026, Day 13

## What changed

- A loan letter that is not one of our samples is **shown**: its text, the details that were found (each with its proof), and boxes to type in the rest. Before, one missing amount, rate or tenure threw the whole reading away.
- The reader knows a bank's table and RBI's Key Facts Statement: "Loan term (year/months/days)", "Interest rate (%) and type", "Pre-payment / Foreclosure charges: Nil".
- What a person types is understood as people write it: "Rs. 45,00,000/-", "240 months", "5/2/2027". "20 years" and "45 lakh" are never converted.
- A detail that was typed in is no longer listed as "did not pass the checks".
- A letter dated after 11 December 2026 is no longer refused as "in the future".
- The Upload page names the file, brings the result into view (on a phone it opened below the screen), and says at once when photos cannot be read, as on the hosted website.

## Why

The team uploaded a PDF that was not in the list and saw nothing. A person with a real letter would have stopped there.

## Result

| | Before | Now |
|---|---|---|
| 14 loan letters in other words and layouts (made in a word processor and a browser, 2 of them scans) | 14 refused | 14 shown |
| A page that is not a loan letter | refused | refused |
| The 60 sample letters | 960 of 960 details | 960 of 960 |
| 140 scans and photos of the samples: a wrong value shown as found | 0 | 0 |

## Limits

- Measured with the scripted demo reader. The live AI reads free sentences better, and was not measured on these letters.
- The hosted website cannot read photos or scanned PDFs.
- A confirmed letter is saved as confirmed; it does not become a loan the agents analyse. They work on the dataset's loans.
- A date on day 29 to 31 is not accepted (the engine's rule in version 1).

## How to reproduce

`python3 -m pytest -q tests/agents/document_reader/test_own_letters.py`
