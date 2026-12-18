# Review of the Refinance Monitor (18 December 2026)

A separate Claude agent that had not seen the code being written reviewed the Refinance Monitor and ran each finding against the real code (probe scripts, not opinions). It found no High defect and judged the verdict itself sound. Every real finding is fixed with tests (the repository's tests all pass; 51 for this agent). Every enforcement rule was also broken on purpose (25 mutations, the first 14 before the review and 11 after) and a test failed each time.

| # | Severity | Finding | Fix |
|---|---|---|---|
| 1 | Medium | A tool result the output gate refused (an impossible fee) was still used as evidence, so a verdict was derived from it and the run came out "ready" | The gate is applied before a result becomes evidence; a refused result is never evidence |
| 2 | Medium | The AI could drop the person's declined saving (the alert check then said "raise the alert"), and the last alert answer won | The declined saving must be exactly the person's when they gave one, and cannot be invented when they did not; the first answer stands |
| 3 | Medium | The end of the date window in the request was ignored, so a window of Jan to Feb reported the October and December changes; life events had no end at all | `until` must be the request's, and life events are cut at it |
| 4 | Medium | Negotiate was decided on savings before each option's own cost, while transfers are ranked after cost, so it could pick the option that nets less | Both sides are judged after their own cost (`saving_after_cost`, in the engine) and the reasons say so. This clarifies grilling M3: "saving" means after cost |
| 5 | Low | The teaser note said "Switching does not pass the checks today" under a Switch verdict (to a different offer) | The note says the teaser does not pass and names the offer the switch is to |
| 6 | Medium (for the claim) | The accuracy sweep's "differences" counter could never be non-zero (a disagreement became a hand-over, counted elsewhere), and its check shares the derivation's logic | A hand-over now counts as a failure in the headline; the report says plainly that a wrong derivation matching those three rules could not be caught by the sweep, and that the unit tests check each rule |
| 7 | Low | A test assertion that was always true | Fixed to check that the teaser is named |
| 8 | Low | The same-lender check on a repo-linked loan, or on another loan, wrongly made the run say a fee was needed | The check is refused unless it is the request's loan and priced on the lender's MCLR |
| 9 | Low | The role card said a refused tool hands over while the code records it and carries on; the spec claimed more than the tests proved | The role card says what the code does; tests added for findings 2 and 3, and the mutation count is stated |
| extra | Low | The AI chose how many benchmark changes were listed | The AI may not set `limit`; every change in the window is listed |

Not changed, by design: a teaser is not looked for when no offer was checked (a loan with under a year left, as in DC02) or when the AI skips the comparison for a loan that has a passing switch; the fee the person gives lives on the shared service for the whole run (as for every agent).
