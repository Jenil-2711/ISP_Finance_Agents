# 01: The agent's tools and the person's values

**What to build:** the registry the agent runs with: exactly the nine role-card tools, each checked against the request (own loans only; amounts, income and fixed rate only as the person gave them).

**Blocked by:** none

**Status:** done

- [x] The tools offered to the model equal the role card's list
- [x] Another borrower's loan is refused
- [x] An amount, income or fixed rate the person did not give is refused; none given at all means ask
- [x] An event Scenario does not handle (new offer, letter) is refused

## Comments

Done 18 Dec 2026. `scenario_registry` in `src/loanpilot/agents/scenario/scenario.py`.
