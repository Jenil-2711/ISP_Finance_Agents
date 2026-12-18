# Review of the Planner (18 December 2026)

A separate Claude agent that had not seen the code being written reviewed the Planner and ran each finding against the real code (probe scripts, not opinions). All findings that were real are fixed, each with tests (851 tests now pass across the repository; 85 for this agent). Every enforcement rule was also broken on purpose (a mutation check) and a test failed each time.

| # | Severity | Finding | Fix |
|---|---|---|---|
| 1 | Medium | Numbers written as words ("twenty thousand"), "5k", "1e5", "10 times", "half" got through the reasons' number check | Reasons must be in words only: any digit, number word, fraction, percent sign or invisible character is refused (grilling P6). The figures come from the engine, shown by code |
| 2 | Medium | The check confirmed a figure existed somewhere, not that it belonged to the option named | No longer applies: the AI writes no figures at all |
| 3 | Medium | The hand-over leaked a name unless `known` was passed twice | The runtime's own `known` is the default |
| 4 | Medium | The Planner could push the route past its own step (explainer, number check, explainer), leaving steps recorded that never ran | The Planner's route tool accepts one choice; after that it is refused |
| 5 | Medium | Options priced for another borrower or loan were accepted | Checked against the request: the case is handed over |
| 6 | Medium | A prepayment option had no affordability, so prepaying twice one's savings could be recommended | The engine marks a prepayment bigger than the savings "not affordable" (and a loan order for more than the savings); the Planner never recommends it, and can still recommend not prepaying |
| 7 | Medium-low | Rule-breach flags were lost for an income drop | The loans in a drop plan are included |
| 8 | Low-medium | The same loan-order question (300000 and 300000.0) made two decisions | The amount is normalised and shown in the title |
| 9 | Low | A refused attempt by the AI (with an invented figure) was shown as a failure to the person | The AI's own refused attempts are not shown |
| 10 | Low | "Ask for more options" only worked after every decision was recorded; the checkpoint kept no state | Allowed first; the checkpoint now holds the decisions and what was recorded |
| 11 | Low | Running a session twice duplicated its decisions | A session runs once |
| 12 | Low | An oversized list of "what would change it" caused a confusing refusal | At most 5 items, with a clear message |
| 13 | Low | The accuracy sweep was partly circular and the documents overclaimed | The report states its scope and the 278 loans the engine refuses to price are counted, not skipped silently |

Not changed, by design: the loan-order decision always uses the engine's yearly-return ranking whatever the goal (skill 49); the prompt now says so. DC01, DC02 and DC06 are not covered until the Refinance Monitor exists.
