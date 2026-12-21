"""Record a case's AI answers, and replay them when a paused case continues, so nothing done before the pause is asked of the AI again (D-066).

When the live AI's requests for today run out, the orchestrator pauses the case and saves, in its checkpoint, every answer the AI gave in
this run. When the limit resets, the case runs again with those answers replayed in order: the agents send the same requests (the engine's
figures are the same every time), get the same answers without a request being spent, and arrive exactly where the case stopped, even in the
middle of an agent. From there the live AI answers.

Each saved answer is kept with a fingerprint of the request it answered. A replayed answer is used only if the new request has the same
fingerprint; at the first difference the replay stops for good and the live AI answers from that point. So a replay can never hand an
agent an answer to a different question: at worst it spends requests it could have saved.
"""

import hashlib
import json

from ..llm import MAX_TOKENS, LLMResponse, ToolCall, Usage

_LETTERS = str.maketrans("0123456789", "ghijklmnop")  # the fingerprint in letters only: a run of digits in a saved record could look like a number


def fingerprint(system: str, messages: list[dict], tools) -> str:
    text = json.dumps({"system": system, "messages": messages, "tools": [t.get("name") for t in tools or ()]}, sort_keys=True, default=str)
    return hashlib.sha256(text.encode("utf-8")).hexdigest().translate(_LETTERS)


def response_to_dict(r: LLMResponse) -> dict:
    return {"text": r.text, "tool_calls": [{"id": c.id, "name": c.name, "arguments": c.arguments} for c in r.tool_calls],
            "usage": {"input_tokens": r.usage.input_tokens, "output_tokens": r.usage.output_tokens}, "stop_reason": r.stop_reason,
            "model": r.model, "provider_turn": r.provider_turn}


def response_from_dict(d: dict, *, replayed: bool = True) -> LLMResponse:
    usage = Usage(0, 0) if replayed else Usage(int(d["usage"]["input_tokens"]), int(d["usage"]["output_tokens"]))  # a replayed answer cost nothing now
    return LLMResponse(str(d.get("text") or ""), tuple(ToolCall(c["id"], c["name"], dict(c["arguments"])) for c in d.get("tool_calls") or ()), usage,
                       str(d.get("stop_reason") or "end_turn"), str(d.get("model") or ""), d.get("provider_turn"))


class RecordingClient:
    """Wraps the case's AI client: replays saved answers while the requests match, then asks the real client and records each answer."""

    def __init__(self, inner, replay=()):
        self.inner = inner
        self.replay = list(replay or ())
        self.recorded: list[dict] = []
        self.replayed = 0
        self.diverged = False

    def complete(self, *, system: str, messages: list[dict], tools, model: str = "", max_tokens: int = MAX_TOKENS) -> LLMResponse:
        key = fingerprint(system, messages, tools)
        i = len(self.recorded)
        if not self.diverged and i < len(self.replay):
            saved = self.replay[i]
            if saved.get("key") == key:
                self.recorded.append(saved)
                self.replayed += 1
                return response_from_dict(saved["response"])
            self.diverged = True  # a different request: never use a saved answer for it, or for anything after it
        if self.replayed and getattr(self.inner, "calls", None) == 0:
            self.inner.calls = self.replayed  # for the fallback client this is the middle of a case: it must never switch models now
        response = self.inner.complete(system=system, messages=messages, tools=tools, model=model, max_tokens=max_tokens)
        self.recorded.append({"key": key, "response": response_to_dict(response)})
        return response

    def __getattr__(self, name):  # everything else is the real client's own (describe, everything_sent, DemoModel.calls ...), and only if it has it
        return getattr(self.inner, name)
