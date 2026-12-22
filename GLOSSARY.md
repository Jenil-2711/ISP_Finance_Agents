# LoanPilot

LoanPilot helps a borrower in India understand a loan, re-plan it when life changes, and decide whether switching lenders really saves money. The AI reasons, code enforces, and the person decides.

## Language

### The parts

**Calculation engine**:
Ordinary, tested code that does every calculation and applies every rule. No **Agent** ever does arithmetic.
_Avoid_: calculator, maths module, backend

**Agent**:
An AI part with one job and one clear hand-off. It reads, notices, compares or explains, and it never calculates.
_Avoid_: bot, assistant, chatbot

**Document Reader**:
The **Agent** that takes the borrower's loan papers, reads out the **Loan details**, and hands them to the borrower to check before anything else happens.
_Avoid_: extractor, OCR, receptionist

**Scanned letter**:
A sanction letter given as photos of its pages or as a scanned PDF, rather than a PDF with a text layer. The **Document Reader** reads it with OCR on the borrower's own computer and says so on screen. (OCR names the reading technique, never the **Agent**.)
_Avoid_: image upload, picture letter

**Refinance Monitor**:
The **Agent** that keeps watching for things that affect a loan: an RBI rate change, an income change, a bonus, or a better **Offer** from another lender.
_Avoid_: watchman, tracker, alert bot

**News search engine**:
The **Refinance Monitor**'s "brain", not an **Agent** of its own. It reads real RBI, bank and newspaper news every 15 minutes, has the AI report each rate number with its exact sentence, and lets code check the number before the **Calculation engine** applies it as a **Market move**.
_Avoid_: news agent, news bot, crawler

**Market move**:
A rate change for a whole loan type (or for the repo rate) found in checked news. The **Calculation engine** applies it from today to every lender, so a floating loan gets it at its next reset; a fixed loan never moves.
_Avoid_: news rate, rate tip

**Scenario agent**:
The **Agent** that, when something changes, sets up the "what if" options and has the **Calculation engine** price each one.
_Avoid_: simulator

**Planner**:
The **Agent** that picks the best of the options the **Scenario agent** priced and proposes it to the borrower.
_Avoid_: advisor, recommender

**LoanPilot Help**:
The help chat for signed-in people. It answers questions about using LoanPilot and its loan words, from the project's own help guide only, can say where the person's own cases stand, and politely refuses anything outside the app. It is not an **Agent**: it calls no tool and decides nothing. Its history is the person's own and is deleted after 3 months.
_Avoid_: chatbot, assistant, agent

**Explainer**:
The **Agent** that tells the borrower in simple language why the **Planner** chose what it chose, using only figures the **Calculation engine** produced.
_Avoid_: summariser, narrator

### The loan and its papers

**Loan papers**:
A sanction letter, key facts statement or loan statement that the borrower gives to the **Document Reader**.
_Avoid_: documents, files, upload

**Loan details**:
The facts about a loan that every calculation needs: amount, rate, tenure, fees and charges.
_Avoid_: loan data, loan terms, loan record

**Citation**:
The exact sentence or table cell in the **Loan papers** that a value was read from, shown beside the value so the borrower can check it against the paper.
_Avoid_: source, reference, evidence

**Field status**:
Every **Loan details** field the **Document Reader** reads is **found**, **uncertain** (with the reason) or **missing**. A field the paper does not state is **missing**, never inferred.
_Avoid_: confidence, flag

**Confirmation**:
The borrower's check of the **Loan details** the **Document Reader** read. Nothing is calculated until the borrower confirms.
_Avoid_: verification, approval

**Missing information**:
A value the maths needs that the papers do not state and the borrower does not know. The **Agent** stops and asks for it. It never assumes a value, and not even zero.
_Avoid_: blank, default, unknown, assumed value

**Offer**:
A lender's published terms for a new loan or a balance transfer, from the rate table.
_Avoid_: deal, quote

**Teaser offer**:
An **Offer** with a low headline rate but high fees. It is ranked by total cost over the whole loan, and the **Explainer** says so when the cheapest offer is a teaser.
_Avoid_: promotional rate

### Switching

**Switching cost**:
Everything it costs to move a loan: processing fee, any foreclosure charge the rules allow, other charges, and 18% GST on the fees.
_Avoid_: transfer fee, exit cost

**Break-even month**:
The month in which the money saved by switching has paid back the **Switching cost**.
_Avoid_: payback period

**Margin check**:
A switch passes only if its **Break-even month** is in the first half of the months left and within 36 months.
_Avoid_: threshold

**Verdict**:
The Refinance answer, exactly one of **Switch**, **Stay**, **Negotiate** (ask the current lender to reprice) or **Wait** (a lock-in blocks a switch now, or the saving is not there yet). It is advice; the borrower decides.
_Avoid_: decision, recommendation, ruling

### Who decides

**Human decision**:
The borrower approves, changes or rejects every proposal. The **Agent** suggests the best option; it never decides.
_Avoid_: sign-off, override
