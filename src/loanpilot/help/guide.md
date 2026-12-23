# LoanPilot Help guide

The only source LoanPilot Help answers from. Each section is one topic; the assistant is given the sections closest to a question.

## What LoanPilot is
LoanPilot is an AI agent that plans a loan, re-plans it when life changes, and says whether switching lenders really saves money. It is built for Indian borrowers with home, car, education, personal and small-business loans. The principle: the AI reasons, code enforces, and you decide. Every number you see comes from the calculation engine, which is ordinary tested code, never from the AI. All data are synthetic: the 1,000 borrowers, their 1,483 loans, the 16 lenders and the 216 offers are made for the project. The rate news is real; the loans it is applied to are synthetic. LoanPilot was made by Team LoanPilot, Jenil Charadva and Jay Patel, at Ahmedabad University.

## Signing in and creating an account
Use Create account with your name, email and a password of at least 6 characters; the name is required. You can also press Continue with Google to sign in with a Google account. If the project asks you to confirm your email, open the link in the message you receive, then sign in. Forgot password? sends a reset link to your email. Signing in is needed to see the screens, to start a case, to read a letter, to decide on a proposal and to use LoanPilot Help. Sign out is in the Menu. Without signing in you can still read How it works, Trust, Team and the Disclaimer and privacy page.

## The top bar and the menu
The top bar has the quick links Portfolio, Loan, Rules, Events, Trace and Upload, a borrower picker (choose a demo borrower or type an id such as B0005, then press Go), the Demo tour button and your name. Menu opens every page: Portfolio, Events, Upload a letter, Try it, How it works, Trust, Team, Disclaimer and privacy, Demo tour and Sign out. On a phone, the quick links and the borrower picker are inside the Menu. Nothing is greyed out: if no borrower, loan or case is chosen yet, the page says so and lets you choose one.

## The home sphere
After you sign in, the home page shows a sphere of floating cards. If you have started cases or confirmed a letter, your own cards float at the front in green, and each one opens your case. If you have nothing of your own yet, the sphere shows what LoanPilot can do, and each card opens that part of the site. In demo mode the sphere shows real screens from the eight demo cases. Drag to turn the sphere, scroll to move closer, and press the grid button to see all the cards flat.

## The Demo tour
The Demo tour button in the top bar (or in the Menu) shows the whole project in ten steps over the real pages: a borrower, a loan and its charts, the rules, the events, the live trace of a real case, the explanation, the approval, a letter with a hidden instruction, and Trust. Use Back, Next and Exit, or press Escape to leave. Auto-play moves on by itself. The tour starts at most one real switch-or-stay case, only if that borrower has none yet, and says so before it does. It never reads a letter for you: Read it now is your button.

## The portfolio page
The portfolio page shows one borrower: monthly income, the EMI burden as a share of income, spare money after EMIs and expenses, savings, and the engine's affordability check (ok, stretched or not affordable). It lists the borrower's loans and cases, and any news banner. Open a loan to see it in detail, or go to Events to start a case.

## The loan page and its charts
The loan page shows one loan: the rate it pays today and where that rate comes from (the benchmark plus the lender's spread), when the rate next resets, the EMI, the balance and the months left. Three charts show how the balance falls, how much of each EMI is interest and how much is principal, and how the tenure changed. Rules opens the RBI rules for this loan.

## The rules page
The rules page shows which RBI rule applies to the loan, what it allows on prepayment and foreclosure charges and on lock-in, and whether the contract keeps to it. A term that breaks a rule is shown as a flag for you, not a legal finding. Rules R1 to R7 were checked against official RBI sources; rule R8, GST at 18% on fees and charges, rests on secondary sources only.

## Events: starting a case
The Events page (the event simulator) starts a case for the agents. The choices are: a rate change the engine found (press Analyse this change on a benchmark move), an income change (give the new monthly income), a bonus (the amount, plus the return you expect from investing and whether it is before or after tax), Should I switch lenders? (checks every current offer for a loan), and Which loan should I pay down first? (needs at least two loans). Starting a case opens its live trace. Nothing is decided without you, and nothing here can move money or switch a loan.

## What a case is and its states
A case is one event, one proposal and one decision by you. Its states are: new; analysing (the agents are working); paused (the AI's daily limit ran out, it continues by itself); waiting for your approval (a proposal is ready); approved, changed or rejected (you decided); handed over (the agents stopped and need you); and failed. A decision is final. A proposal whose numbers did not pass the number check can never be approved.

## The live trace
The trace page shows each agent at work, each tool it used and what the tool returned, as it happens. Tools only read: no tool can write, pay, apply or switch. When the case finishes the trace says Finished. Each case has pages for the trace, the scenarios, the refinance check, the explanation and the approval.

## Why a case was handed over
A case is handed over when the agents need something only you can give, or when a check stopped them. Common reasons: a value only you know is missing (for a bonus, the return you expect from investing, and whether it is before or after tax; for a rate change, the date it took effect); no option is affordable; the cost cap was reached; or the process restarted while the case was running. The case page says why, shows a form for what is needed, and has a Resume button. LoanPilot never assumes a missing value, not even zero.

## Why a case is paused
LoanPilot uses Google Gemini's free tier, which allows 500 AI requests a day, shared by everyone. When the day's limit runs out, a case stops where it is and saves everything done so far as a checkpoint; every page of that case says Paused: AI limit for today. Nothing is decided while it waits. When the limit resets, at midnight Pacific time (13:30 in India), the case continues by itself from its checkpoint. It never switches to the demo model. LoanPilot Help also stops for the day when the limit runs out. So that everyone can use the AI, one person can start 25 cases and read 25 letters a day; the count starts again at 13:30 India time.

## The explanation and the number check
The Explainer agent writes the explanation in plain words, but it never types a number: code fills every figure with the engine's exact value, and each figure is marked as an engine figure. The number check compares every figure with the engine before you see it. If one does not match, the text is rejected and written again, up to three tries; after that you see the engine's own figures as a plain table. The explanation ends with the note: Estimate. Confirm with your bank before you act.

## The approval: deciding
On the approval page you see the recommendation, the other options and the explanation. You can Approve (the plan is saved as your new baseline), Change (choose another option shown) or Reject (with a reason). Only you can decide: on the website, a case can be decided only by the person who started it. The decision is recorded with what was recommended. LoanPilot never moves money, applies for a loan, signs anything or switches a lender.

## Should I switch lenders?
The Refinance Monitor checks every current offer for your loan, counts the switching cost (processing fee, charges and GST) and the break-even month, and answers Switch, Stay, Negotiate (ask your lender to reprice) or Wait (a lock-in is still running). The answer is derived by code from the engine's checks; the AI can only record it. A teaser offer, with a low headline rate but high fees, is ranked by total cost over the whole loan.

## A bonus: prepay or invest?
For a bonus, LoanPilot compares paying down the loan with investing the money, at the return you give. The return you expect, and whether it is before or after tax, is yours to give: it is never assumed. If the bonus is more than your savings, the prepayment options are marked not affordable and the explanation says so.

## A rate change and the options
When a benchmark rate changes, LoanPilot shows the options: keep the EMI and change the tenure, keep the end date and change the EMI, or a mix. The Planner recommends only the engine's first choice among the options the engine does not flag; stretched and not affordable options are never recommended. If you name no goal, it uses the lowest total cost and says so.

## Which loan to pay down first
With two or more loans, LoanPilot ranks which loan to pay down first by the yearly return of prepaying each loan after its charges, not by total interest saved. Give the amount you could put towards your loans.

## Uploading a sanction letter
The Upload page reads a sanction letter with the Document Reader. Choose a sample letter, your own file (a text PDF, or up to 5 photos of the pages in order), or a hard case. It reads 16 loan details and shows each with the exact sentence it came from and a status: found, uncertain or missing. Check each value, edit it if needed, type in anything missing, and press Confirm these details; Cancel discards the letter. Nothing is used until you confirm. Never upload a real customer's letter: use the samples. A letter with a hidden instruction aimed at the AI is stopped. On the hosted website, photos and scanned PDFs cannot be read, because the free server cannot run the OCR engine; text PDFs work.

## Why a letter was handed over
A loan letter from any bank can be uploaded as a PDF with selectable text. If some details could not be read, even the amount, the rate or the tenure, the letter is still shown and you type those details in the red boxes. The Document Reader hands a letter over when the file is not a loan document, when it holds more than one loan, when a photo is too unclear, when it finds a hidden instruction aimed at the AI, or when the PDF holds text that a person cannot see (such as white or tiny letters). If the letter gives two different values for one detail, that detail is marked uncertain for you to check. The page says what is needed. You can try another file or type the missing values from your paper.

## News banners
The news search engine reads 29 official and newspaper sources every 15 minutes. The AI reports each rate number with its exact sentence, and code checks the sentence, the number and the direction before the engine uses it. A change that the data's own past moves already explain is not applied again. A checked move can open a case and show a banner on the borrower's page. The news is real; the loans and rates it is applied to are synthetic.

## Try it
Try it runs the eight demo cases: DC01 a switch that pays, DC02 a switch that does not pay, DC03 an expensive prepayment on a fixed loan, DC04 a bonus to prepay or invest, DC05 a tenure stretched after a rate hike, DC06 a low headline rate (a teaser), DC07 several loans and which to pay first, DC08 a business loan with charges. You can run them live or read the recorded runs.

## How it works, Trust and Team
How it works explains the five agents, the number check and your approval, which agents run for each kind of event, the 26 read-only tools and the data. Trust shows how LoanPilot was tested, what it gets wrong or cannot do, and the controls. Team shows the people who made LoanPilot (Jenil Charadva and Jay Patel, Ahmedabad University), the repository, the slides, the one-pager and the contact emails.

## The five agents
The Document Reader reads your sanction letter and stops to ask when anything is missing. The Refinance Monitor watches the rates and the news and checks whether switching pays. The Scenario agent prices every what-if with the calculation engine. The Planner chooses the engine's first choice among the safe options. The Explainer explains the plan in plain words, with every figure filled in by code. After them, the number check verifies every figure, and you decide.

## Privacy and your data
Names, addresses, PAN, Aadhaar, account and phone numbers are hidden before any AI reads anything. LoanPilot Help keeps your chat history under your own account, visible only to you, and deletes each message automatically 3 months after it was written; Clear history deletes it at once. Do not type real account numbers or personal details anywhere on the site. The disclaimer and privacy page is linked at the bottom of every screen.

## Demo mode and live AI
The footer says whether the agents run on the live AI (Google Gemini) or in demo mode. In demo mode a scripted stand-in plays the AI's part, and every number and check is still the real engine's. The footer also shows the AI requests used today out of 500.

## When the site is slow or cannot reach the server
The backend runs on a free server that sleeps after 15 minutes with no visitors; the first visit after that can take about a minute while it wakes. If a page says it cannot reach the LoanPilot server, wait a moment and press Retry or Try again. Nothing is changed when a request fails.

## Loan words: EMI, tenure and interest
EMI is the equated monthly instalment, the fixed amount you pay each month; part of it is interest and part repays the principal. The tenure is the number of months still to pay. Total cost means the interest over the rest of the loan plus charges paid now. Your EMI is not the cost of your loan: a longer tenure lowers the EMI but raises the total interest.

## Loan words: floating and fixed rates, repo, MCLR and reset
A floating rate is a benchmark plus the lender's spread; when the benchmark changes, the rate changes at the loan's next reset. Benchmarks include the RBI repo rate, a lender's MCLR, and a lender's reference rate. A fixed rate does not move with the benchmark. The reset frequency says how often a floating rate is updated.

## Loan words: prepayment, foreclosure, lock-in and balance transfer
A part-prepayment pays off part of the loan early; a foreclosure pays off all of it. Lenders may charge for either, within the RBI rules, plus GST. A lock-in period is a time during which a switch or a foreclosure is not allowed or costs more. A balance transfer moves the loan to another lender, usually for a lower rate; it pays only if the saving is more than the switching cost.

## What LoanPilot Help can and cannot do
LoanPilot Help answers questions about using LoanPilot and the loan words it uses, and it can tell you where your own cases stand. It answers only from this guide. It does not give financial advice, does not state loan figures (those come from the engine on each page), and does not answer questions outside LoanPilot. You can send 30 messages a day.
