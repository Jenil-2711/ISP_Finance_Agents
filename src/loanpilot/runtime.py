"""The agent runtime: one safe loop in which an AI agent may call tools.

Every safety rule lives here once, so no agent can skip it:
  * personal data is masked before anything is sent to the model (skill 02);
  * uploaded text is screened for hidden instructions and wrapped as data (skill 44);
  * temporary failures are retried, then handed over (skills 46, 45);
  * every call is logged and counted against the cost cap (skill 48);
  * the agent can only call registered tools, with checked arguments;
  * any doubt ends in a hand-over to a person, never a guess.
"""

import json
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Callable, Sequence

from .agent import Budget, CostCapReached, HandOverNeeded, RunLog, with_retry
from .guards import screen_input, wrap_document
from .llm import DEFAULT_PRICING, MAX_TOKENS, AIDailyLimit, LLMClient, LLMError, Pricing
from .privacy import mask, mask_structure
from .store import KnownPersonalData
from .untrusted import screen_values
from .tools import ToolError, ToolRegistry

Observer = Callable[[dict], None]


@dataclass
class RunResult:
    run_id: str
    text: str
    steps: list[dict] = field(default_factory=list)
    cost: Decimal = Decimal(0)
    tool_results: list[dict] = field(default_factory=list)  # every tool result, in order


class AgentRuntime:
    def __init__(
        self,
        client: LLMClient,
        registry: ToolRegistry,
        log: RunLog,
        budget: Budget,
        known: KnownPersonalData = KnownPersonalData(),
        *,
        model: str,
        pricing: Pricing = DEFAULT_PRICING,
        max_steps: int = 8,
        max_tokens: int = MAX_TOKENS,
        observer: Observer | None = None,
        sleep: Callable[[float], None] = lambda s: None,
    ):
        self.client, self.registry, self.log, self.budget, self.known = client, registry, log, budget, known
        self.model, self.pricing, self.max_steps, self.max_tokens = model, pricing, max_steps, max_tokens
        self.observer, self.sleep = observer, sleep
        self.on_done: Callable[[], None] | None = None

    def _emit(self, run_id: str, kind: str, **details: object) -> dict:
        event = {"run_id": run_id, "kind": kind, **details}
        if self.observer:
            self.observer(event)
        return event

    def _mask(self, text: str) -> str:
        return mask(text, self.known.names, self.known.addresses).text

    def run(
        self,
        run_id: str,
        system: str,
        user_text: str,
        *,
        document: str | None = None,
        tool_names: Sequence[str] | None = None,
        agent: str | None = None,
    ) -> RunResult:
        """Run the agent until it answers. Raises HandOverNeeded when it must stop.

        `agent` (preferred) gives the run exactly the tools on that agent's role card, and nothing else. A tool the
        card lists that does not exist is an error, so a typo in a card cannot quietly remove a tool.
        """
        if agent is not None:
            if tool_names is not None:
                raise ValueError("give either agent or tool_names, not both")
            from .role_cards import allowed_tools

            tool_names = allowed_tools(agent)
            missing = [t for t in tool_names if t not in self.registry.names()]
            if missing:
                raise ValueError(f"the role card of {agent} lists tools that do not exist in this run: {missing}")
        allowed = list(tool_names) if tool_names is not None else self.registry.names()
        tools = self.registry.definitions(allowed)
        content = self._mask(user_text)
        if document is not None:
            screen = screen_input(document)
            if not screen.clean:
                self.log.write(run_id, "44 screen-prompt-injection", "blocked", reasons=list(screen.reasons))
                self._emit(run_id, "blocked", reasons=list(screen.reasons))
                raise HandOverNeeded("the document was blocked: " + "; ".join(screen.reasons), "44 screen-prompt-injection", "check the document")
            content += "\n\n" + self._mask(wrap_document(document))
        messages: list[dict] = [{"role": "user", "content": content}]
        result = RunResult(run_id, "")
        safe_system = self._mask(system)

        for step in range(1, self.max_steps + 1):
            self._emit(run_id, "model_call", step=step)
            try:
                resp = with_retry(
                    lambda: self.client.complete(system=safe_system, messages=messages, tools=tools, model=self.model, max_tokens=self.max_tokens),
                    run_id, "model-call", self.log, sleep=self.sleep,
                )
            except AIDailyLimit as exc:  # not a hand-over: the orchestrator pauses the case and continues it when the limit resets (D-066)
                self.log.write(run_id, "model-call", "daily_limit", error=str(exc))
                raise
            except LLMError as exc:
                self.log.write(run_id, "model-call", "failed", error=str(exc))
                raise HandOverNeeded("the AI model could not be used", str(exc), "check the API key and try again") from exc
            cost = self.pricing.cost(resp.usage)
            result.cost += cost
            self.log.write(run_id, "model-call", "usage", step=step, model=resp.model or self.model, input_tokens=resp.usage.input_tokens,
                           output_tokens=resp.usage.output_tokens, cost=cost)
            try:
                self.budget.charge(cost)
            except CostCapReached as exc:
                raise HandOverNeeded("the cost cap was reached", str(exc), "raise the cap or continue by hand") from exc
            if resp.stop_reason == "refusal":  # the model declined: its (empty) answer is never taken as one
                self.log.write(run_id, "model-call", "refused", step=step)
                raise HandOverNeeded("the AI model declined to answer", "model-call: refusal", "continue by hand")
            if resp.stop_reason == "max_tokens":  # cut off mid-answer: a half answer or half a tool call is never used
                self.log.write(run_id, "model-call", "cut_off", step=step)
                raise HandOverNeeded("the AI model's answer was cut off at its length limit", "model-call: max_tokens", "try again or continue by hand")
            messages.append(resp.as_message())
            if not resp.tool_calls:
                result.text = resp.text
                result.steps.append({"step": step, "text": resp.text})
                self._emit(run_id, "answer", text=resp.text, cost=str(result.cost))
                if self.on_done:
                    self.on_done()
                return result

            blocks = []
            for call in resp.tool_calls:
                self._emit(run_id, "tool_call", tool=call.name, arguments=call.arguments)
                try:
                    out = self.registry.call(call.name, call.arguments, allowed)
                    safe = mask_structure(out, self.known.names, self.known.addresses)
                    flagged = []
                    if not getattr(self.registry._tools.get(call.name), "trusted_text", False):
                        safe, flagged = screen_values(safe)  # text aimed at the AI inside a result is removed, never passed on
                    if flagged:
                        self.log.write(run_id, call.name, "blocked", step=step, found=flagged)
                        self._emit(run_id, "blocked", tool=call.name, found=flagged)
                    blocks.append({"type": "tool_result", "tool_use_id": call.id, "content": json.dumps(safe)})
                    result.tool_results.append({"tool": call.name, "arguments": call.arguments, "result": out})
                    self.log.write(run_id, call.name, "ok", step=step)
                    self._emit(run_id, "tool_result", tool=call.name, result=out)
                except ToolError as exc:
                    blocks.append({"type": "tool_result", "tool_use_id": call.id, "content": str(exc), "is_error": True})
                    self.log.write(run_id, call.name, "tool_refused", step=step, error=str(exc))
                    flags = {"needs": getattr(exc, "what", None)} if hasattr(exc, "what") else {}  # a value only the person can give
                    if hasattr(exc, "reason"):
                        flags["handover"] = True  # the engine says a person must look
                    self._emit(run_id, "tool_error", tool=call.name, arguments=call.arguments, error=str(exc), **flags)
                result.steps.append({"step": step, "tool": call.name, "arguments": call.arguments})
            messages.append({"role": "user", "content": blocks})

        raise HandOverNeeded(f"the agent did not finish within {self.max_steps} steps", "runtime", "decide how to continue")
