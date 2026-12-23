"""The security log: every request the backend refuses is written down (PPT "Securing your agentic AI app", protection 5: "every try, refused ones too").

One row per refusal: when, which route, the status, the reason, and the account id if someone was signed in. The request's own content is never
kept (it may hold personal data), and the reason is masked. The rows live in the case store, so on the hosted backend they survive a restart.

What a fooled agent tries inside a case (a tool off its card, another borrower's loan, a wrong verdict) is on that case's trace and in run.jsonl.
Read the log with: python scripts/show_security_log.py
"""

import json
import threading
import time

from starlette.concurrency import run_in_threadpool

REFUSED = frozenset({401, 403, 409, 413, 422, 429, 503})
HEADER = b"x-loanpilot-refused"  # set by the Document Reader when it blocks a letter (the answer itself is a normal hand-over, status 200)
PER_MINUTE = 60  # a flood of refusals never fills the database: the rest of the minute is counted, not written one by one
MAX_REASON = 300


class SecurityLog:
    def __init__(self, store, clock=time.monotonic, alerts=None):
        self.store, self.clock, self.alerts = store, clock, alerts
        self._lock, self._start, self._written, self._skipped = threading.Lock(), clock(), 0, 0

    def write(self, route: str, status: int, reason: str, user_id: str | None = None) -> None:
        """Never raises: a log that cannot be written must not turn a refusal into a server error."""
        if self.alerts:
            self.alerts.saw(status, reason)
        with self._lock:
            if self.clock() - self._start >= 60:
                self._start, self._written = self.clock(), 0
            if self._written >= PER_MINUTE:
                self._skipped += 1
                return
            self._written += 1
            missed, self._skipped = self._skipped, 0
        if missed:
            reason = f"{reason} (and {missed} more refusals before this one)"
        try:
            self.store.add_refusal(route[:200], int(status), reason[:MAX_REASON], user_id)
        except Exception as exc:
            print(f"security log: a refusal could not be saved ({type(exc).__name__})", flush=True)


def reason_in(body: bytes) -> str:
    """The server's own reason. A list of field errors keeps only the field and the message, never the value the person sent."""
    try:
        detail = json.loads(body.decode("utf-8")).get("detail", "")
    except (ValueError, AttributeError):
        return ""
    if isinstance(detail, list):
        return "; ".join(f"{'.'.join(str(x) for x in d.get('loc', ()))}: {d.get('msg', '')}" for d in detail if isinstance(d, dict))
    return str(detail)


class RefusalLogger:
    """Plain ASGI, so the live trace (a stream) passes through untouched. Only a refused answer's small body is looked at."""

    def __init__(self, inner, log: SecurityLog):
        self.inner, self.log = inner, log

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not scope["path"].startswith("/api/"):
            return await self.inner(scope, receive, send)
        status, blocked, body = 0, "", bytearray()

        async def watch(message):
            nonlocal status, blocked
            if message["type"] == "http.response.start":
                status = message["status"]
                headers = message.get("headers", [])
                blocked = next((v.decode("latin-1") for k, v in headers if k.lower() == HEADER), "")
                message = {**message, "headers": [(k, v) for k, v in headers if k.lower() != HEADER]}
            elif status in REFUSED or status == 404:
                body.extend(message.get("body", b"")[:max(0, 4000 - len(body))])
            await send(message)

        await self.inner(scope, receive, watch)
        user = (scope.get("state") or {}).get("user_id")
        route = f"{scope['method']} {scope['path']}"
        if blocked:
            await run_in_threadpool(self.log.write, route, status, blocked, user)
        elif status in REFUSED or (status == 404 and scope["method"] == "POST"):
            await run_in_threadpool(self.log.write, route, status, reason_in(bytes(body)), user)
