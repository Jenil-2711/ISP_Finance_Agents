"""The AI model behind one small interface, so agents can be tested with no internet.

`AnthropicClient` calls the Claude API. `FakeClient` replays scripted answers and records exactly
what it was sent, so tests can prove that personal data never reaches the model.

The API key is read from the environment (ANTHROPIC_API_KEY) and is never stored in the
repository or written to a log.
"""

import copy
import os
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Callable, Protocol, Sequence

from .agent import TemporaryError

# Model names (docs/plan.md, decision D-032)
MODEL_STRONG = "claude-sonnet-5-5"  # Planner and Explainer
MODEL_FAST = "claude-haiku-5-5"  # extraction and classification checks


class LLMError(RuntimeError):
    """A failure that retrying will not fix (a bad key, a bad request)."""


@dataclass(frozen=True)
class Pricing:
    """Rupees per million tokens: the system uses rupees only, everywhere (D-051). The provider lists prices in dollars, so for now the person converts them
    when setting the prices; a mechanism that checks the current rupee-dollar rate and converts them automatically is planned for later."""

    input_per_mtok: Decimal
    output_per_mtok: Decimal

    def cost(self, usage: "Usage") -> Decimal:
        return (Decimal(usage.input_tokens) * self.input_per_mtok + Decimal(usage.output_tokens) * self.output_per_mtok) / Decimal(1_000_000)


# PLACEHOLDER prices, in rupees per million tokens, used only so the cost cap has something to count with until the real
# prices are entered. These numbers are NOT the real price list and are NOT converted from dollars, so every cost shown while they
# stand is only a placeholder and understates what the live AI would cost. Replace through the environment or the constructor.
PLACEHOLDER_PRICING = Pricing(Decimal("3"), Decimal("15"))


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: dict


@dataclass(frozen=True)
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0


@dataclass(frozen=True)
class LLMResponse:
    text: str = ""
    tool_calls: tuple[ToolCall, ...] = ()
    usage: Usage = field(default_factory=Usage)
    stop_reason: str = "end_turn"
    model: str = ""

    def as_message(self) -> dict:
        """This answer as an assistant message, in the form the API expects to see again."""
        blocks: list[dict] = []
        if self.text:
            blocks.append({"type": "text", "text": self.text})
        for c in self.tool_calls:
            blocks.append({"type": "tool_use", "id": c.id, "name": c.name, "input": c.arguments})
        return {"role": "assistant", "content": blocks or [{"type": "text", "text": ""}]}


class LLMClient(Protocol):
    def complete(self, *, system: str, messages: list[dict], tools: Sequence[dict], model: str, max_tokens: int = 2000) -> LLMResponse: ...


class FakeClient:
    """Replays scripted answers. Each item is an LLMResponse, an exception to raise, or a function
    of the call (system, messages, tools) that returns one of those."""

    def __init__(self, script: Sequence[object]):
        self.script = list(script)
        self.calls: list[dict] = []  # everything the "model" was sent

    def complete(self, *, system: str, messages: list[dict], tools: Sequence[dict], model: str, max_tokens: int = 2000) -> LLMResponse:
        self.calls.append({"system": system, "messages": copy.deepcopy(messages), "tools": list(tools), "model": model})
        if not self.script:
            raise LLMError("the fake client has no more scripted answers")
        item = self.script.pop(0)
        if callable(item):
            item = item(system, messages, tools)
        if isinstance(item, BaseException):
            raise item
        assert isinstance(item, LLMResponse)
        return item

    @property
    def everything_sent(self) -> str:
        """All text sent to the model so far, for privacy checks."""
        import json
        return json.dumps(self.calls, default=str)


class AnthropicClient:
    def __init__(self, api_key: str | None = None, timeout: float = 60.0):
        import anthropic

        key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise LLMError("ANTHROPIC_API_KEY is not set")
        self._anthropic = anthropic
        self._client = anthropic.Anthropic(api_key=key, timeout=timeout, max_retries=0)  # retries are ours (skill 46)

    def complete(self, *, system: str, messages: list[dict], tools: Sequence[dict], model: str, max_tokens: int = 2000) -> LLMResponse:
        a = self._anthropic
        try:
            kwargs = dict(model=model, max_tokens=max_tokens, system=system, messages=messages)
            if tools:
                kwargs["tools"] = list(tools)
            r = self._client.messages.create(**kwargs)
        except (a.APITimeoutError, a.APIConnectionError, a.RateLimitError, a.InternalServerError) as exc:
            raise TemporaryError(type(exc).__name__) from exc
        except a.AuthenticationError as exc:
            raise LLMError("the API key was refused") from exc
        except a.APIStatusError as exc:
            if exc.status_code in (408, 409, 429) or exc.status_code >= 500:
                raise TemporaryError(f"API status {exc.status_code}") from exc
            raise LLMError(f"the API refused the request (status {exc.status_code})") from exc
        text = "".join(b.text for b in r.content if b.type == "text")
        calls = tuple(ToolCall(b.id, b.name, dict(b.input)) for b in r.content if b.type == "tool_use")
        return LLMResponse(text, calls, Usage(r.usage.input_tokens, r.usage.output_tokens), r.stop_reason or "", r.model)


ClientFactory = Callable[[], LLMClient]
