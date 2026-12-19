"""A scripted stand-in for the AI, for testing the orchestrator and the backend offline (the live AI is not connected).

It is the backend's own demo model plus the ability to break things on purpose: raise an error the first time an agent is called,
make the Explainer write a figure of its own, make the Monitor try a verdict the engine would not give, or make the Planner choose
something else. Every number in a case still comes from the engine through the tools, so a test of the whole case proves the
orchestrator joins the agents correctly, not that the live AI is any good.
"""


from loanpilot.backend.demo_model import AGENTS, DemoModel, call, say  # noqa: F401  (re-exported for the tests)


class StandIn(DemoModel):
    def __init__(self, svc, *, fail=None, bad_text=False, planner_next="explainer", wrong_verdict=None):
        """`fail`: a dict {agent: exception} raised the first time that agent is called. `bad_text`: the Explainer writes a figure of its own.
        `planner_next`: what the Planner chooses to do next. `wrong_verdict`: the Monitor tries to record this verdict instead of the engine's."""
        super().__init__(svc)
        self.fail, self.bad_text, self._next, self.wrong_verdict = dict(fail or {}), bad_text, planner_next, wrong_verdict

    def complete(self, *, system, messages, tools, model, max_tokens=2000):
        agent = next(a for prefix, a in AGENTS.items() if system.startswith(prefix))
        if agent in self.fail:
            self.calls.append({"system": system, "messages": [], "tools": [], "model": model})
            raise self.fail.pop(agent)
        return super().complete(system=system, messages=messages, tools=tools, model=model, max_tokens=max_tokens)

    def _verdict(self, loan_id):
        return self.wrong_verdict or super()._verdict(loan_id)

    def _planner_next(self):
        return self._next

    def _explainer(self, text, messages, step):
        out = super()._explainer(text, messages, step)
        if not self.bad_text:
            return out
        return say("\n".join(line + " It costs 5 rupees extra." for line in out.text.split("\n")))  # a figure the AI typed itself, in every paragraph
