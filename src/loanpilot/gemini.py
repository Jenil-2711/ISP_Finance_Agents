"""The Google Gemini client (free tier), behind the same small interface as the Claude client, so no agent changes (D-061).

It turns our messages and tool definitions into Gemini's REST format and Gemini's answer back into an LLMResponse:
  * tools are sent as `functionDeclarations` with `parametersJsonSchema` (standard JSON Schema, as our tools already are);
  * a tool result goes back as a `functionResponse` part ({"output": ...} or {"error": ...}) with the call's name and id;
  * Gemini's own turn is sent back **exactly as it came** (every part, with any `thoughtSignature`): Gemini needs the signature
    of its earlier turns during function calling, the way Claude needs its thinking blocks, so the turn is never rebuilt.

Free-tier limits bind on requests, not tokens, so the client
  * paces requests to stay under the per-minute limit (a sliding one-minute window);
  * counts the day's requests in a small file and stops before the daily limit (warning from 80%);
  * treats 429 (too many requests this minute), 500, 503 and 504 as temporary: it waits (as the error asks, at most a minute) and
    retries once, then lets the agent runtime retry and finally hand over; a 429 for the daily quota stops at once.

The key is read from GEMINI_API_KEY and sent only in the `x-goog-api-key` header: it is never logged, stored or put in an error.
Prices are 0 rupees (free tier). Free-tier content may be used by Google to improve its products, so the masking stays on.
"""

from __future__ import annotations

import json
import os
import re
import threading
import time
from collections import deque
from datetime import datetime
from pathlib import Path
from typing import Callable, Sequence
from zoneinfo import ZoneInfo

from .agent import TemporaryError
from .llm import MAX_TOKENS, AIDailyLimit, LLMError, LLMResponse, ToolCall, Usage

DEFAULT_MODEL = "gemini-3.5-flash-lite"  # free tier, about 10 requests a minute and 500 a day (third-party figures; check AI Studio)
DEFAULT_API_VERSION = "v1beta"
DEFAULT_RPM, DEFAULT_RPD = 10, 500
QUOTA_DAY_ZONE = ZoneInfo("America/Los_Angeles")  # we believe the daily quota resets at midnight Pacific time; check AI Studio
WARN_SHARE = 0.8
MAX_WAIT = 60.0  # never wait longer than a minute for one retry
REFUSED = {"SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST", "SPII", "RECITATION", "LANGUAGE", "IMAGE_SAFETY", "IMAGE_PROHIBITED_CONTENT"}
RETRYABLE_FINISH = {"MALFORMED_FUNCTION_CALL", "MALFORMED_RESPONSE", "OTHER"}  # a new try usually gives a usable answer
NO_ID = "gemini-noid-"  # our own id for a call Gemini gave no id; never sent back


class DailyLimitReached(AIDailyLimit):
    """The free tier's requests for today are used up (by our count, or Gemini said so). A case pauses; it does not fall back (D-066)."""


# ---------------------------------------------------------------- limits
class RequestPacer:
    """At most `rpm` requests in any sixty seconds, across every agent in this process (one shared pacer)."""

    def __init__(self, rpm: int, clock: Callable[[], float] = time.monotonic, sleep: Callable[[float], None] = time.sleep):
        self.rpm, self.clock, self.sleep = max(1, rpm), clock, sleep
        self.sent: deque[float] = deque()
        self.lock = threading.Lock()

    def wait_turn(self) -> float:
        """Block until a request may be sent; returns how long it waited."""
        waited = 0.0
        with self.lock:
            while True:
                now = self.clock()
                while self.sent and now - self.sent[0] >= 60:
                    self.sent.popleft()
                if len(self.sent) < self.rpm:
                    self.sent.append(now)
                    return waited
                pause = 60 - (now - self.sent[0]) + 0.05
                self.sleep(pause)
                waited += pause


class DailyCounter:
    """The day's request count, kept so a restart does not forget it: in the case store when one is given (the hosted backend keeps it in its
    database, whose rows survive a restart), else in a small JSON file. No key or content is ever written."""

    def __init__(self, path: Path, limit: int, today: Callable[[], str] | None = None, store=None):
        self.path, self.limit, self.store = Path(path), max(1, limit), store
        self.today = today or (lambda: datetime.now(QUOTA_DAY_ZONE).date().isoformat())
        self.lock = threading.Lock()

    def _read(self) -> dict:
        if self.store is not None:
            return {"day": self.today(), "requests": self.store.ai_requests(self.today())}
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
        return data if data.get("day") == self.today() else {"day": self.today(), "requests": 0}

    def _write(self, data: dict) -> None:
        if self.store is not None:
            self.store.set_ai_requests(data["day"], data["requests"])
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data), encoding="utf-8")
        tmp.replace(self.path)

    def take(self) -> int:
        """Count one request, or raise DailyLimitReached if today's are used up. Returns the count after this one."""
        with self.lock:
            data = self._read()
            if data["requests"] >= self.limit:
                raise DailyLimitReached(f"today's free Gemini requests are used up ({data['requests']} of {self.limit})")
            data["requests"] += 1
            self._write(data)
            return data["requests"]

    def exhaust(self) -> None:
        """Gemini said the daily quota is used up: count it as full until the day turns."""
        with self.lock:
            data = self._read()
            data["requests"] = max(data["requests"], self.limit)
            self._write(data)

    def status(self) -> dict:
        with self.lock:
            n = self._read()["requests"]
        return {"requests_today": n, "requests_per_day": self.limit, "requests_warning": n >= WARN_SHARE * self.limit, "requests_reset_at": next_reset()}


def next_reset(now: datetime | None = None) -> str:
    """When today's free requests come back: the next midnight in the quota's time zone, as a UTC time (the screens show it in the person's own)."""
    from datetime import timedelta, timezone

    here = (now or datetime.now(QUOTA_DAY_ZONE)).astimezone(QUOTA_DAY_ZONE)
    midnight = datetime.combine(here.date() + timedelta(days=1), datetime.min.time(), QUOTA_DAY_ZONE)
    return midnight.astimezone(timezone.utc).isoformat(timespec="seconds")


# ---------------------------------------------------------------- the format, both ways
def gemini_tools(tools: Sequence[dict]) -> list[dict]:
    """Our tool definitions ({name, description, input_schema}) as one Gemini `tools` entry."""
    if not tools:
        return []
    return [{"functionDeclarations": [{"name": t["name"], "description": t.get("description", ""), "parametersJsonSchema": t["input_schema"]} for t in tools]}]


def gemini_contents(messages: list[dict]) -> list[dict]:
    """Our conversation (the Anthropic-style shape the runtime keeps) as Gemini `contents`."""
    names: dict[str, str] = {}  # tool-call id -> tool name, for the results
    out = []
    for m in messages:
        content = m["content"]
        if m["role"] == "assistant":
            for b in content if isinstance(content, list) else []:
                if b.get("type") == "tool_use":
                    names[b["id"]] = b["name"]
            if m.get("provider_turn"):  # Gemini's own turn, sent back unchanged (thought signatures included)
                out.append(m["provider_turn"])
                continue
            parts = []
            for b in content if isinstance(content, list) else [{"type": "text", "text": str(content)}]:
                if b.get("type") == "text" and b.get("text"):
                    parts.append({"text": b["text"]})
                elif b.get("type") == "tool_use":
                    call = {"name": b["name"], "args": b.get("input") or {}}
                    if not str(b["id"]).startswith(NO_ID):
                        call["id"] = b["id"]
                    parts.append({"functionCall": call})
            out.append({"role": "model", "parts": parts or [{"text": ""}]})
            continue
        if isinstance(content, str):
            out.append({"role": "user", "parts": [{"text": content}]})
            continue
        parts = []
        for b in content:
            if b.get("type") == "tool_result":
                raw = b.get("content")
                if b.get("is_error"):
                    response = {"error": raw if isinstance(raw, str) else json.dumps(raw)}
                else:
                    try:
                        response = {"output": json.loads(raw) if isinstance(raw, str) else raw}
                    except ValueError:
                        response = {"output": raw}
                fr = {"name": names.get(b["tool_use_id"], "unknown_tool"), "response": response}
                if not str(b["tool_use_id"]).startswith(NO_ID):
                    fr["id"] = b["tool_use_id"]
                parts.append({"functionResponse": fr})
            elif b.get("type") == "text":
                parts.append({"text": b.get("text", "")})
        out.append({"role": "user", "parts": parts})
    return out


def from_gemini(body: dict, turn: int) -> LLMResponse:
    """Gemini's answer as our LLMResponse. A blocked prompt or a safety stop is a refusal; a cut-off is max_tokens."""
    usage = body.get("usageMetadata") or {}
    used = Usage(int(usage.get("promptTokenCount", 0)) + int(usage.get("toolUsePromptTokenCount", 0)),
                 int(usage.get("candidatesTokenCount", 0)) + int(usage.get("thoughtsTokenCount", 0)))
    model = body.get("modelVersion", "")
    if (body.get("promptFeedback") or {}).get("blockReason"):
        return LLMResponse(usage=used, stop_reason="refusal", model=model)
    candidates = body.get("candidates") or []
    if not candidates:
        raise LLMError("Gemini gave no answer")
    cand = candidates[0]
    finish = cand.get("finishReason", "STOP")
    if finish in REFUSED:
        return LLMResponse(usage=used, stop_reason="refusal", model=model)
    if finish in RETRYABLE_FINISH:
        raise TemporaryError(f"Gemini finish reason {finish}")
    if finish not in ("STOP", "MAX_TOKENS", "FINISH_REASON_UNSPECIFIED"):
        raise LLMError(f"Gemini could not give a usable answer (finish reason {finish})")
    content = cand.get("content") or {"role": "model", "parts": []}
    parts = content.get("parts") or []
    text = "".join(p.get("text", "") for p in parts if "text" in p and not p.get("thought"))  # a thought summary is not the answer
    calls = []
    for i, p in enumerate(parts):
        if "functionCall" in p:
            fc = p["functionCall"]
            calls.append(ToolCall(fc.get("id") or f"{NO_ID}{turn}-{i}", fc["name"], dict(fc.get("args") or {})))
    stop = "max_tokens" if finish == "MAX_TOKENS" else ("tool_use" if calls else "end_turn")
    return LLMResponse(text, tuple(calls), used, stop, model, provider_turn={"role": "model", "parts": parts})


def _retry_delay(body: dict) -> float | None:
    for d in (body.get("error") or {}).get("details") or []:
        if str(d.get("@type", "")).endswith("RetryInfo"):
            m = re.fullmatch(r"([\d.]+)s", str(d.get("retryDelay", "")))
            if m:
                return float(m.group(1))
    return None


def _is_daily(body: dict) -> bool:
    for d in (body.get("error") or {}).get("details") or []:
        for v in d.get("violations") or []:
            if "perday" in str(v.get("quotaId", "")).lower().replace("_", ""):
                return True
    return False


# ---------------------------------------------------------------- the client
class GeminiClient:
    """LLMClient for Gemini. One pacer and one daily counter are shared by every client in the process (see `shared_limits`)."""

    def __init__(self, *, api_key: str | None = None, model: str | None = None, api_version: str | None = None,
                 pacer: RequestPacer | None = None, counter: DailyCounter | None = None, http=None, timeout: float = 120.0,
                 sleep: Callable[[float], None] = time.sleep):
        self._key = api_key or os.environ.get("GEMINI_API_KEY")
        if not self._key:
            raise LLMError("GEMINI_API_KEY is not set")
        self.model = model or os.environ.get("LOANPILOT_GEMINI_MODEL") or DEFAULT_MODEL
        self.api_version = api_version or os.environ.get("LOANPILOT_GEMINI_API_VERSION") or DEFAULT_API_VERSION
        default_pacer, default_counter = shared_limits()
        self.pacer, self.counter = pacer or default_pacer, counter or default_counter
        self.sleep, self.timeout = sleep, timeout
        self.http = http or _UrllibHttp(timeout)  # Python's own HTTP client: no extra dependency
        self.turns = 0

    @property
    def url(self) -> str:
        return f"https://generativelanguage.googleapis.com/{self.api_version}/models/{self.model}:generateContent"

    def complete(self, *, system: str, messages: list[dict], tools: Sequence[dict], model: str = "", max_tokens: int = MAX_TOKENS) -> LLMResponse:
        # `model` is the Claude name the agents carry; the Gemini model is this client's own setting
        body = {"systemInstruction": {"parts": [{"text": system}]}, "contents": gemini_contents(messages),
                "generationConfig": {"maxOutputTokens": max_tokens}}
        if tools:
            body["tools"] = gemini_tools(tools)
        for attempt in (1, 2):
            self.counter.take()  # raises DailyLimitReached before a request that would go over
            self.pacer.wait_turn()
            r = self._post(body)
            if r.status_code == 200:
                self.turns += 1
                return from_gemini(r.json(), self.turns)
            err = self._json(r)
            if r.status_code == 429 and _is_daily(err):
                self.counter.exhaust()
                raise DailyLimitReached("Gemini says today's free requests are used up")
            if r.status_code in (429, 500, 503, 504):
                if attempt == 1:
                    self.sleep(min(MAX_WAIT, _retry_delay(err) or 10.0))
                    continue
                raise TemporaryError(f"Gemini status {r.status_code}")
            raise LLMError(self._refusal_text(r.status_code, err))
        raise AssertionError("not reached")

    def _post(self, body: dict):
        try:
            return self.http.post(self.url, json=body, headers={"x-goog-api-key": self._key, "Content-Type": "application/json"})
        except OSError as exc:  # no network, a timeout, a refused connection (urllib's errors are OSErrors)
            raise TemporaryError(f"Gemini could not be reached: {type(exc).__name__}") from exc

    @staticmethod
    def _json(r) -> dict:
        try:
            return r.json()
        except ValueError:
            return {}

    def _refusal_text(self, status: int, err: dict) -> str:
        message = str((err.get("error") or {}).get("message", ""))[:200]
        if "api key" in message.lower() or status in (401, 403):
            return "the Gemini API key was refused"
        if status == 404:
            return f"the Gemini model {self.model!r} was not found (set LOANPILOT_GEMINI_MODEL to a model your key can use)"
        return f"Gemini refused the request (status {status}): {message}"


class _Response:
    def __init__(self, status: int, raw: bytes):
        self.status_code, self._raw = status, raw

    def json(self):
        return json.loads(self._raw.decode("utf-8") or "{}")


class _UrllibHttp:
    """A tiny POST with urllib. It follows HTTPS_PROXY and SSL_CERT_FILE from the environment, like the rest of the app."""

    def __init__(self, timeout: float):
        self.timeout = timeout

    def post(self, url: str, json: dict, headers: dict):
        import json as _json
        import urllib.error
        import urllib.request

        req = urllib.request.Request(url, data=_json.dumps(json).encode("utf-8"), headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                return _Response(r.status, r.read())
        except urllib.error.HTTPError as e:  # a non-200 answer still has a body worth reading
            return _Response(e.code, e.read())


_SHARED: dict = {}
_SHARED_LOCK = threading.Lock()


def shared_limits(data_dir: str | Path | None = None, store=None) -> tuple[RequestPacer, DailyCounter]:
    """The process's one pacer and one daily counter (kept in the case store when one is given, else in a file in the data folder, so it
    survives a restart). The first call decides; later calls get the same two."""
    with _SHARED_LOCK:
        if "pacer" not in _SHARED:
            folder = Path(data_dir or os.environ.get("LOANPILOT_DATA_DIR") or ".loanpilot")
            _SHARED["pacer"] = RequestPacer(int(os.environ.get("LOANPILOT_GEMINI_RPM") or DEFAULT_RPM))
            _SHARED["counter"] = DailyCounter(folder / "gemini-requests.json", int(os.environ.get("LOANPILOT_GEMINI_REQUESTS_PER_DAY") or DEFAULT_RPD), store=store)
        return _SHARED["pacer"], _SHARED["counter"]
