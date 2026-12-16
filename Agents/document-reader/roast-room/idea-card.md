# The idea card given to the Roast Room

The Roast Room (four advisors in the style of Hormozi, Graham, Buffett and Musk, two rounds) was given the business question below. Its answer is in [verdict.md](verdict.md); how it was run is in [README.md](README.md).

**Question:** How should LoanPilot's Document Reader be designed so that it sells?

**Idea in one line:** an AI agent reads a loan sanction letter, shows each of 16 loan details next to the sentence it came from, stops and asks when anything is missing, and hands the confirmed facts to the planning agents. Code does every calculation; the AI never invents a number; the person decides.

**Who it is for:** a borrower with a home, car or personal loan who wants to know if they should prepay, re-plan or switch lenders, and who today cannot read their own sanction letter.

**What is built:** the reader, a confirmation screen with proof for each value, 60 sample letters, a hand-over when the paper is not usable, and tests; it runs on a scripted demo reader until the live AI is connected.
