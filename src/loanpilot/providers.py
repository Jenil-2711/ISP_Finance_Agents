"""Which AI runs the agents: the demo model (default), Google Gemini's free tier, or Claude (D-061).

LOANPILOT_PROVIDER = demo | gemini | anthropic   (unset: demo; but an ANTHROPIC_API_KEY alone still means Claude, as before)
  gemini     needs GEMINI_API_KEY; model LOANPILOT_GEMINI_MODEL (default gemini-3.5-flash-lite); prices 0 rupees
  anthropic  needs ANTHROPIC_API_KEY; the Claude client is kept unchanged so a key can be used later

The demo model stays the default and the fallback. If the chosen provider has no key, the app runs on the demo model and says why.
If the provider fails on the **first** call of a case (unreachable, key refused), that whole case runs on the demo model and the case
says so; after a refused key, later cases go straight to the demo model until the day turns or the app restarts.
**Today's requests used up is never a reason to change models** (D-066, superseding that part of D-061): the error goes through to the
orchestrator, which pauses the case with a checkpoint and continues it, on the live AI, when the limit resets. A failure **after** the first call is never swapped mid-case (two models in one conversation would not be
honest): the case hands over to a person, as before.
"""

from __future__ import annotations

import os
import threading
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Callable, Sequence

from .agent import TemporaryError
from .llm import MAX_TOKENS, AIDailyLimit, LLMClient, LLMError, LLMResponse, Pricing

PROVIDERS = ("demo", "gemini", "anthropic")
FREE = Pricing(Decimal(0), Decimal(0))


@dataclass(frozen=True)
class Choice:
    provider: str  # what was asked for
    live: bool  # a live AI will be used (its key is set)
    model: str  # the model that will answer ("demo model" for the demo)
    note: str  # one plain sentence for the screen


def choose(env: dict | None = None) -> Choice:
    env = os.environ if env is None else env
    asked = (env.get("LOANPILOT_PROVIDER") or ("anthropic" if env.get("ANTHROPIC_API_KEY") else "demo")).strip().lower()
    if asked not in PROVIDERS:
        return Choice(asked, False, "demo model", f"LOANPILOT_PROVIDER is {asked!r}, which is not demo, gemini or anthropic, so the agents run on the demo model.")
    if asked == "gemini":
        from .gemini import DEFAULT_MODEL

        model = env.get("LOANPILOT_GEMINI_MODEL") or DEFAULT_MODEL
        if not env.get("GEMINI_API_KEY"):
            return Choice(asked, False, "demo model", "Gemini was chosen but GEMINI_API_KEY is not set, so the agents run on the demo model.")
        return Choice(asked, True, model, f"Live mode: the agents use Google Gemini ({model}, free tier). Every figure still comes from the calculation engine, and every check still runs.")
    if asked == "anthropic":
        from .llm import MODEL_STRONG

        if not env.get("ANTHROPIC_API_KEY"):
            return Choice(asked, False, "demo model", "Claude was chosen but ANTHROPIC_API_KEY is not set, so the agents run on the demo model.")
        return Choice(asked, True, MODEL_STRONG, "Live mode: the agents use the Claude API. Every figure still comes from the calculation engine, and every check still runs.")
    return Choice("demo", False, "demo model", "Demo mode: no live AI is chosen, so the agents run on a scripted stand-in. Every figure still comes from the calculation engine, and every check still runs.")


def live_client(choice: Choice) -> LLMClient:
    if choice.provider == "gemini":
        from .gemini import GeminiClient

        return GeminiClient(model=choice.model)
    from .llm import AnthropicClient

    return AnthropicClient()


def pricing_for(choice: Choice) -> Pricing | None:
    """Gemini's free tier costs 0 rupees; None keeps the default (Claude) prices."""
    return FREE if choice.live and choice.provider == "gemini" else None


# ---------------------------------------------------------------- the fallback
class _Breaker:
    """After a refused key or a used-up day, skip the live AI until the day turns (or the app restarts)."""

    def __init__(self):
        self.lock, self.reason, self.day = threading.Lock(), None, None

    def trip(self, reason: str) -> None:
        with self.lock:
            self.reason, self.day = reason, datetime.now().date()

    def open_reason(self) -> str | None:
        with self.lock:
            if self.reason and self.day != datetime.now().date():
                self.reason = None
            return self.reason


BREAKER = _Breaker()
STICKY = ("API key was refused", "was not found", "is not set")  # failures that will not mend within the day; a one-off error is not (a used-up day pauses, D-066)


class FallbackClient:
    """The live client, with the demo model as fallback for a case whose first call fails. One per case run."""

    def __init__(self, live: Callable[[], LLMClient], demo: Callable[[], LLMClient], choice: Choice, breaker: _Breaker | None = None):
        self.choice, self.breaker, self._demo = choice, breaker or BREAKER, demo  # the module's breaker, looked up now (the app reads the same one)
        breaker = self.breaker
        self.fallback_reason: str | None = breaker.open_reason()
        self.active: LLMClient | None = None
        self.calls = 0
        if self.fallback_reason is None:
            try:
                self.active = live()
            except LLMError as exc:
                self._fall_back(str(exc))
        if self.active is None:
            self.active = demo()

    def _fall_back(self, reason: str) -> None:
        self.fallback_reason = reason
        if any(w in reason for w in STICKY):
            self.breaker.trip(reason)
        self.active = self._demo()

    def complete(self, *, system: str, messages: list[dict], tools: Sequence[dict], model: str = "", max_tokens: int = MAX_TOKENS) -> LLMResponse:
        self.calls += 1
        try:
            return self.active.complete(system=system, messages=messages, tools=tools, model=model, max_tokens=max_tokens)
        except AIDailyLimit:
            raise  # never the demo model for a used-up day: the case pauses and continues on the live AI (D-066)
        except (LLMError, TemporaryError) as exc:
            if self.calls > 1 or self.fallback_reason:
                raise  # mid-case: never swap models; the runtime retries or hands over
            self._fall_back(str(exc))
            return self.active.complete(system=system, messages=messages, tools=tools, model=model, max_tokens=max_tokens)

    def describe(self) -> dict:
        """What actually answered this case, for the case record and the screen."""
        if self.fallback_reason:
            return {"provider": "demo", "model": "demo model", "asked": self.choice.provider, "fallback": self.fallback_reason}
        return {"provider": self.choice.provider, "model": self.choice.model}

    @property
    def everything_sent(self) -> str:  # privacy checks read what the answering client was sent
        return getattr(self.active, "everything_sent", "")


def client_factory(choice: Choice, demo: Callable[[], LLMClient]) -> Callable[[], LLMClient]:
    """The factory an app uses: the demo model when no live AI is chosen, else the live AI with the demo model as fallback."""
    if not choice.live:
        return demo
    return lambda: FallbackClient(lambda: live_client(choice), demo, choice)
