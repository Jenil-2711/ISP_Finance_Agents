# An agent never assumes a missing value: it stops and asks

When a value the maths needs is missing from the **Loan papers** and the borrower does not know it, the **Agent** stops, lists exactly what it needs, and waits. It never fills the gap, not even with zero, and it explains why a calculation on incomplete information is false and misleading, even if the borrower insists on continuing. A wrong number that looks exact is worse than no number for a borrower making a money decision.

## Considered Options

- **Use zero and flag it** (decision D-024, 12 Dec 2026, e.g. a zero MCLR repricing fee): dropped, because a flag is easy to miss and the answer still looks exact.
- **Let the borrower force it through with a warning**: dropped, for the same reason.

## Consequences

`same_lender_repricing` and any other engine function that defaults a missing value to zero must refuse instead, until the value is given. D-024 is superseded by D-036.
