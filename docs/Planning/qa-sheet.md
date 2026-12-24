# Q&A sheet for the Expo

Short answers to the questions we expect on **24 December 2026**. Each answer gives where to point if someone wants proof. Keep answers to two or three sentences; offer the repository (QR code on the one-pager) for detail.

## The idea

**What does LoanPilot do, in one line?**
It plans a loan, re-plans it when the rate, income or a bonus changes, and says whether switching lenders really saves money after every cost. The person always decides.

**How is it different from the lender apps (GoCredit, MinEMI, Paisabazaar)?**
They earn money when you take or move a loan, so they never say "don't switch". LoanPilot takes no lender money, counts every switching cost, re-plans when life changes, and keeps watching (slide 8).

**Who would pay?**
Employers, as a financial-wellness benefit from the HR budget; borrowers could also pay directly. Our proposed price is ₹999 per enrolled borrower a year. That is our riskiest assumption and it is untested: we will ask HR teams and borrowers (slide 9).

**Why now?**
Since Oct 2024 every new loan comes with a Key Facts Statement and an all-in APR. Since Jan 2026 floating loans to individuals have no foreclosure charge. The repo rate rose 0.75 points in Oct to Dec 2026, so borrowers must choose again. And AI agents can now read and explain while tested code does the maths.

## Trust and numbers

**Why does the AI never do arithmetic?**
AI models are unreliable with numbers (FinanceBench: GPT-4-Turbo with retrieval was wrong or refused on 81% of questions). So every figure comes from the calculation engine, ordinary tested code. The AI reads, chooses which tool to use and writes words.

**How do you know a number is right?**
The project has 1,661 automated tests. The Explainer writes sentences with blanks, code fills every figure from the engine, and any number the AI types is refused. Across 2,476 explanations and 21,302 figures, none differed from the engine.

**What happens when the AI is wrong?**
A wrong or missing number is refused, and the AI gets three tries. After that the case is handed to a person with a saved checkpoint, and the engine's figures are shown as a plain table. The default is to do nothing, never to guess.

**What if a value is missing, like the lender's fee?**
It is never assumed, not even zero (our ADR 0001). LoanPilot asks the person. The switch answer is shown meanwhile, marked incomplete.

**Can it move money or switch my loan?**
No. It cannot pay, prepay, apply for, sign or switch anything, and its tools are read-only. It only advises, and you approve, change or reject.

## Safety and privacy

**How is personal data protected?**
Names, PAN, Aadhaar, account numbers, phone numbers and addresses are masked before any AI sees anything, and tests check exactly what the AI received. Scanned letters are read by OCR on the computer itself, so the picture never leaves it.

**What if someone hides instructions in a letter or an article?**
Uploaded text, tool results and news are treated as data, never as instructions. Hidden instructions are screened and the item is stopped: we show a planted letter and a planted news article being dropped. The Document Reader can only read; it cannot recommend.

**Which AI do you use?**
Google Gemini's free tier (gemini-3.5-flash-lite), because we have no budget for a paid key. Without a key, or if Gemini fails at the start of a case, the app runs on a clearly labelled demo model. Every figure is the engine's either way. The Claude connection is kept for later.

## Data and rules

**Why synthetic data?**
Real loan data is confidential and we cannot get it. Dataset v1 has 1,000 borrowers, 1,483 loans, 16 lenders and 216 offers, generated from a fixed seed and frozen with checksums. The RBI repo rate history is real.

**Then what is real?**
The RBI repo rates, the RBI rules, and the news the news search engine reads. The borrowers, loans and lenders are made up.

**What are the rules, and how were they checked?**
Rules R1 to R8 come from RBI circulars and directions: no prepayment or foreclosure charge on floating loans to individuals, the choices a lender must offer at a rate reset, disclosed charges on fixed loans, business-loan charges from 2026 (R5), external benchmarks, and GST on charges. R1 to R7 were checked against RBI's own documents. R8 (GST at 18% on charges) rests on secondary sources until we check an official notice. The rules panel shows each rule's status.

**What is not verified yet?**
GST at 18% (R8), the NBFC layers we gave our made-up lenders, and typical lender fees. The accuracy figures were measured with a scripted stand-in for the AI; live runs use Gemini.

## The news search engine

**What is it?**
The Refinance Monitor's "brain", not a sixth agent. Every 15 minutes it reads 29 sources (RBI, the Finance Ministry, NHB, SIDBI, SBI, HDFC and ICICI rate pages, and newspapers). It matches news to the loan type, has the AI quote each number's exact sentence, checks it in code, and the engine applies it at the loan's next reset.

**Could a newspaper make up a rate?**
Official sources outrank newspapers, and a newspaper-only number is marked lower priority. Every number needs its source link and exact sentence, which code checks. The person still opens the case and decides.

**Does a repo hike count twice when banks report it too?**
No. A bank's rise of the same size within 15 days of an RBI move is taken as the same move and not applied again, even when the article doesn't say it follows RBI. The trade-off: a bank's own rise of the same size in that window would be missed.

**Is it live?**
Yes. It has read the live sites from our online backend since 22 December. A few government sites refuse our server, so the footer can say "partly paused"; the rest are read every 15 minutes. The first live days also gave us two wrong readings (an article looking back at old moves, and a "from 7.40% onwards" advert line). Both are now refused in code: when a number is not clear, there is no notice.

## What is next

**What would you build next?**
Real lender data with a partner, asking HR teams and borrowers whether they would pay, handwritten letters, SMS alerts, and explanations in Hindi and Gujarati.

**What did you learn?**
Checking an AI's sentence is never airtight, so the figures must never pass through the AI. Code that enforces a rule beats asking the AI to remember it.
