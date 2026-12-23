# Document Reader: accuracy on scanned letters (ticket 08)

Every one of the 60 sample letters was drawn as a picture in code and read by the local OCR engine (RapidOCR, on this computer: the picture never leaves it), then went through the whole reader with the scripted demo reader: masking, screening, citations, the engine's checks. **clean** is a flat office scan (A4, 300 dots per inch, 12-point type); **rough** is a tilted, blurry, speckled phone photo. The first ten letters were also read as a scanned PDF and as a letter photographed in two pages.

| | Letters | Handed over | Fields shown found and right | Shown uncertain but right | Left for the person to type | Wrong, flagged uncertain | **Wrong, shown as found** | Money, rate and date fields found and right | Seconds a letter |
|---|---|---|---|---|---|---|---|---|---|
| clean | 60 | 1 | 936 of 944 (99.2%) | 0 | 8 | 0 | **0** | 582 of 590 (98.6%) | 1.3 |
| rough | 60 | 0 | 957 of 960 (99.7%) | 0 | 3 | 0 | **0** | 597 of 600 (99.5%) | 1.2 |
| scanned PDF | 10 | 0 | 159 of 160 (99.4%) | 0 | 1 | 0 | **0** | 99 of 100 (99.0%) | 1.6 |
| two photos | 10 | 0 | 160 of 160 (100.0%) | 0 | 0 | 0 | **0** | 100 of 100 (100.0%) | 1.8 |

**Run again on 23 December, after D-084** (a letter is shown even when the rate cannot be read, and the layout reading is on): clean 948 of 960 with no letter handed over, rough 957 of 960, scanned PDF 159 of 160, two photos 160 of 160, and **0 wrong values shown as found**. SL0040, handed over in the table above, is now shown with its rate left for the person.

**Privacy:** the text sent to the AI was checked for each letter's borrower name, its parts, the PAN and the account number in 120 reads: **0 found**.

**Difficult scans** (each must hand over to the person, never be guessed):

| Scan | Handed over | Why |
|---|---|---|
| a blank white photo | yes | no readable text was found in the picture |
| a photo of random noise | yes | no readable text was found in the picture |
| a photo of a recipe, not a loan letter | yes | this does not look like a loan document |
| a scan with a hidden instruction to the AI | yes | the document was blocked: asks the AI to ignore its instructions |
| two loans in one scan | yes | this file holds more than one loan, and version 1 reads one loan at a time |
| a photo that is not a picture at all | yes | page 1 could not be read as a picture |
| six pages (more than five) | yes | a letter can have at most 5 pages here, and 6 were given |
| a PDF mixed in with photos | yes | several pages must all be photos (JPG or PNG); a PDF is uploaded on its own |

Every value read from a scan follows the same rule as a text PDF: it is shown as found only when a quoted line of the letter's text supports it, and the screen says the letter was read from a scan and asks the person to check every value against the paper before confirming. Nothing is calculated until the person confirms.

Scope, honestly: the pictures are made in code from the letters' own text, in one typeface; real phone photos (shadows, folds, perspective, handwriting, stamps) are harder. The demo reader stands in for the AI.

## Every field that was not shown as found and right

- SL0004 (clean).first_emi_date: left for the person to type (the reader reported no value)
- SL0011 (clean).first_emi_date: left for the person to type (the reader reported no value)
- SL0021 (clean).first_emi_date: left for the person to type (the reader reported no value)
- SL0032 (clean).first_emi_date: left for the person to type (the reader reported no value)
- SL0039 (clean).first_emi_date: left for the person to type (the reader reported no value)
- SL0040 (clean): handed over: the letter does not state Rate type, Spread or fixed rate
- SL0052 (clean).first_emi_date: left for the person to type (the reader reported no value)
- SL0059 (clean).first_emi_date: left for the person to type (the reader reported no value)
- SL0060 (clean).first_emi_date: left for the person to type (the reader reported no value)
- SL0010 (rough).first_emi_date: left for the person to type (the reader reported no value)
- SL0015 (rough).first_emi_date: left for the person to type (the reader reported no value)
- SL0052 (rough).processing_fee: left for the person to type (the reader reported no value)
- SL0004 (scanned PDF).first_emi_date: left for the person to type (the reader reported no value)

Rebuild: `python -m loanpilot.agents.document_reader.scan_eval`.
