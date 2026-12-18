# 02: Recommend, enforcing the engine's first choice

**What to build:** the recording tool: the AI names an option by id with reasons; code accepts only a priced, unflagged, first-ranked option with engine-only figures.

**Blocked by:** 01

**Status:** done

- [x] DC05, DC04, DC03 and DC08 recommend the engine's first choice; DC07 puts the 20.45% personal loan first
- [x] An unpriced option, a flagged option, a lower-ranked option, a second recommendation are all refused with the reason
- [x] Reasons with a made-up or rounded figure are refused (later replaced by the words-only rule, ticket 06)

## Comments

Done 18 Dec 2026. `record_recommendation` is a new run tool on the role card.
