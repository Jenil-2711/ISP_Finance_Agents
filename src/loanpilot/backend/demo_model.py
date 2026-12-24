"""The demo model: a scripted stand-in for the AI, used only when no AI key is set.

It plays the four case agents (Scenario, Refinance Monitor, Planner, Explainer), told apart by the first words of the system prompt.
It does only what a careful model would be asked to do: fetch the evidence, record the engine's own first choice, write one plain
sentence with a slot for each paragraph, and choose the next step. It never calculates and never writes a figure: every number in a
case still comes from the engine through the tools, and every check (the engine's ranking, the verdict, the number check) still runs.

So a demo case is a real run of the real agents, orchestrator, checks and approval, with a stand-in where the AI's judgement would be.
The backend says so everywhere: `/api/health` reports the mode, and every case carries it. Connect a key and the live AI replaces this.
"""

import json
import re

from ..agents.explainer.explainer_eval import BASE, TEMPLATES
from ..agents.refinance_monitor.monitor import _facts
from ..agents.refinance_monitor.monitor_eval import oracle
from ..llm import LLMResponse, ToolCall, Usage

AGENTS = {"You are the Scenario agent": "scenario", "You are the Refinance Monitor": "monitor", "You are the Planner": "planner", "You are the Explainer": "explainer"}


def call(name: str, **args) -> LLMResponse:
    return LLMResponse(tool_calls=(ToolCall(name, name, args),), usage=Usage(1, 1), stop_reason="tool_use")


def say(text: str) -> LLMResponse:
    return LLMResponse(text=text, usage=Usage(1, 1))


class DemoModel:
    def __init__(self, svc, svc_for=None):
        self.svc = svc
        self.svc_for = svc_for or (lambda loan_id: self.svc)  # a person's own loan is in their own copy of the service
        self.calls: list[dict] = []  # everything the "model" was sent, so privacy can be checked
        self.agents: list[str] = []  # the order in which the agents were asked

    def complete(self, *, system, messages, tools, model, max_tokens=None):
        self.calls.append({"system": system, "messages": json.loads(json.dumps(messages, default=str)), "tools": list(tools), "model": model})
        agent = next(a for prefix, a in AGENTS.items() if system.startswith(prefix))
        if not self.agents or self.agents[-1] != agent:
            self.agents.append(agent)
        text = messages[0]["content"]
        step = sum(1 for m in messages if m["role"] == "assistant")
        return getattr(self, "_" + agent)(text, messages, step)

    @property
    def everything_sent(self) -> str:
        return json.dumps(self.calls, default=str)

    # ------------------------------------------------------------------ the agents
    def _verdict(self, loan_id: str) -> str:
        return oracle(self.svc_for(loan_id), loan_id)

    def _planner_next(self) -> str:
        return "explainer"

    def _monitor(self, text, messages, step):
        loan = re.search(r"Loan: (LN\d+)", text)
        if re.search(r"Event: rate_change", text):  # what changed in the benchmarks, and when this loan next resets
            since = re.search(r"since (\d{4}-\d{2}-\d{2})", text).group(1)
            script = [call("detect_benchmark_changes", since=since)] + ([call("get_next_reset", loan_id=loan.group(1))] if loan else []) + [say("done")]
            return script[step]
        loan_id = loan.group(1)
        f = _facts(self.svc_for(loan_id), loan_id)
        script = [call("scan_better_offers", loan_id=loan_id), call("check_rules", loan_id=loan_id),
                  call("compare_loan_offers", amount=float(f["amount"]), months=f["months"], loan_type=f["loan_type"], credit_score=f["credit_score"], balance_transfer=True)]
        if self.svc_for(loan_id).loan_row(loan_id)["benchmark_type"] == "mclr":
            script.append(call("check_same_lender_repricing", loan_id=loan_id))
        script += [call("record_verdict", loan_id=loan_id, verdict=self._verdict(loan_id)), say("done")]
        return script[step]

    def _scenario(self, text, messages, step):
        event = re.search(r"Event: (\w+)", text).group(1)
        loan = (re.search(r"Loan: (LN\d+)", text) or [None, None])[1]
        borrower = re.search(r"Borrower: (B\d+)", text).group(1)
        if event == "rate_change":
            script = [call("replan_rate_change", loan_id=loan), call("run_standard_scenarios", loan_id=loan), say("")]
        elif event == "income_change":
            income = re.search(r"income the person gave \(rupees\): ([\d.]+)", text).group(1)
            script = [call("replan_income_change", borrower_id=borrower, new_monthly_income=float(income)), say("")]
        else:  # bonus
            amount = re.search(r"Amounts the person named \(rupees\): ([\d.]+)", text).group(1)
            script = [call("replan_part_prepayment", loan_id=loan, amount=float(amount)), call("compare_prepay_vs_invest", loan_id=loan, amount=float(amount)), say("")]
        return script[step]

    def _planner(self, text, messages, step):
        borrower = re.search(r"Borrower: (B\d+)", text).group(1)
        decisions = [json.loads(line) for line in text.splitlines() if line.startswith("{")]
        if not decisions:  # which loan first: the tool registers its own decision and returns its id and options
            amount = re.search(r"Amounts the person named \(rupees\): ([\d.]+)", text)
            if step == 0:
                return call("prioritise_prepayment", borrower_id=borrower, amount=float(amount.group(1)) if amount else 1)
            try:
                result = json.loads(messages[2]["content"][0]["content"])
            except ValueError:  # the tool refused (for example no amount was named): stop here and let the real refusal become the hand-over
                return say("")
            if step == 1:
                return call("record_recommendation", decision_id=result["decision_id"], option_id=result["options"][0]["option_id"], reasons=["It is the engine's first choice."])
            return [None, None, call("choose_next_step", next_step=self._planner_next(), reason="the recommendation is recorded"), say("done")][step]
        script = [call("record_recommendation", decision_id=d["decision_id"], option_id=d["engine_ranking_best_first"][0], reasons=["It is the engine's first choice."]) for d in decisions]
        script += [call("choose_next_step", next_step=self._planner_next(), reason="the recommendations are recorded"), say("done")]
        return script[step]

    def _explainer(self, text, messages, step):
        """One paragraph per tag, in the sentences the explainer's own evaluation uses (they pass the number check on every loan): the AI's job here is only the words,
        and every figure is a slot that code fills with the engine's exact value."""
        paragraphs = []
        for tag, slot in re.findall(r"\[(\w+)\] .*? The answer slot is \{([\w.]+)\}", text):
            block = text[text.index(f"[{tag}] "):]
            block = block.split("\n\n[", 1)[0]
            slots = set(re.findall(r"^\s+\{([\w.]+)\} =", block, re.M))
            if f"{tag}.rec.emi" in slots and f"{tag}.rec.end_date" in slots:
                sentence = TEMPLATES["options"].replace("@BASE@", BASE if f"{tag}.base.total_interest" in slots else "")
            elif f"{tag}.rec.return_pct" in slots:
                sentence = TEMPLATES["prepayment_order"]
            elif f"{tag}.rec.total_emi" in slots:
                sentence = TEMPLATES["income_drop"]
            elif f"{tag}.verdict" in slots:
                sentence = "The answer is {" + tag + ".verdict}. {" + tag + ".reason1}" + (
                    " Offer {" + tag + ".offer} would cost {" + tag + ".switching_cost} to switch to, and saves {" + tag + ".net_saving} after that." if f"{tag}.offer" in slots else "")
            else:
                sentence = "My answer for this is {" + slot + "}."
            # what the engine ruled out, in its own words, so a short list of options is never a mystery ("why is prepaying not offered?")
            sentence += "".join(" I left out {T.left%d.label}: {T.left%d.why}." % (k, k) for k in (1, 2) if f"{tag}.left{k}.label" in slots)
            paragraphs.append(f"[{tag}] " + sentence.replace("T.", f"{tag}."))
        return say("\n".join(paragraphs))
