"""The LoanPilot backend as an always-on web service (Render), so the website on Vercel works for anyone, with nothing to install.

It is `serve_site.py` (the real backend, unchanged, with the new site at "/") plus two things for a public address:
  * CORS, so a page served from another address (the Vercel site) may call the API and open the live trace;
  * a sign-in lock: every request that changes something (a POST to /api/...: starting or resuming a case, reading a letter, a decision,
    the news check) must carry the person's Supabase login (Authorization: Bearer <access token>). Reading (GET: borrowers, loans, charts,
    the live trace) stays open. Without it anyone who found the address could use up the AI's daily requests.
The backend's own code is not changed, and a laptop (serve_site.py) has no lock.

Render runs it with (render.yaml at the repository root):
    python -m uvicorn host_api:app --app-dir 3d-website --host 0.0.0.0 --port $PORT

LOANPILOT_ALLOWED_ORIGINS            the web addresses allowed to call the API, comma-separated, e.g. "https://loanpilot.vercel.app".
                                     Not set, or "*": any address. No cookies are ever accepted.
LOANPILOT_SUPABASE_URL               the Supabase project's URL and its publishable key (both public: they are in the website too).
LOANPILOT_SUPABASE_PUBLISHABLE_KEY   With both set, the sign-in lock is on; with either missing, it is off.
"""

import hashlib
import json
import os
import threading
import time

from fastapi.middleware.cors import CORSMiddleware
from starlette.concurrency import run_in_threadpool

from serve_site import app

origins = [o.strip().rstrip("/") for o in (os.environ.get("LOANPILOT_ALLOWED_ORIGINS") or "*").split(",") if o.strip()]
SUPABASE_URL = (os.environ.get("LOANPILOT_SUPABASE_URL") or "").strip().rstrip("/")
SUPABASE_KEY = (os.environ.get("LOANPILOT_SUPABASE_PUBLISHABLE_KEY") or "").strip()
LOCKED = bool(SUPABASE_URL and SUPABASE_KEY)
REMEMBER = 300  # seconds a checked login is trusted before Supabase is asked again
NEED = "Please sign in first: starting a case, reading a letter and deciding need your LoanPilot account."
EXPIRED = "Your sign-in has expired or is not valid. Please sign in again."
UNREACHABLE = "Can't check your sign-in right now (the login service did not answer). Nothing was changed. Please try again in a minute."

_seen: dict[str, tuple[float, str]] = {}  # sha256 of a token -> (trusted until, user id); never the token itself
_seen_lock = threading.Lock()


def check_token(token: str) -> str | None:
    """The user id behind a Supabase access token, or None if Supabase says it is not valid. Raises if Supabase cannot be asked."""
    import httpx

    key, now = hashlib.sha256(token.encode()).hexdigest(), time.time()
    with _seen_lock:
        hit = _seen.get(key)
        if hit and hit[0] > now:
            return hit[1]
    r = httpx.get(f"{SUPABASE_URL}/auth/v1/user", headers={"apikey": SUPABASE_KEY, "Authorization": f"Bearer {token}"}, timeout=10)
    if r.status_code in (400, 401, 403):
        return None
    if r.status_code != 200:
        raise RuntimeError(f"the login service answered {r.status_code}")
    user_id = str((r.json() or {}).get("id") or "")
    if not user_id:
        return None
    with _seen_lock:
        if len(_seen) > 5000:
            _seen.clear()
        _seen[key] = (now + REMEMBER, user_id)
    return user_id


class SignInLock:
    """Plain ASGI, so the live trace (a stream) passes through untouched. Every POST under /api/ needs a checked login. A GET stays open; if it
    carries a login that checks out, the app is told whose it is (`request.state.user_id`), so /api/me can answer with that person's own
    cases and letters (D-070). The account id comes only from Supabase's answer, never from anything the browser says."""

    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        if not (LOCKED and scope["type"] == "http" and scope["path"].startswith("/api/")):
            return await self.inner(scope, receive, send)
        auth = dict(scope.get("headers") or []).get(b"authorization", b"").decode("latin-1")
        token = auth[7:].strip() if auth[:7].lower() == "bearer " else ""
        if scope["method"] != "POST":
            user = None
            if token:
                try:
                    user = await run_in_threadpool(check_token, token)
                except Exception:  # reading never fails on the login service: the person is simply not known for this request
                    user = None
            return await self.inner(self._as(scope, user), receive, send)
        if not token:
            return await self._refuse(scope, send, 401, NEED)
        try:
            user = await run_in_threadpool(check_token, token)
        except Exception:  # never let a request through unchecked
            return await self._refuse(scope, send, 503, UNREACHABLE)
        if not user:
            return await self._refuse(scope, send, 401, EXPIRED)
        return await self.inner(self._as(scope, user), receive, send)

    @staticmethod
    def _as(scope, user):
        """The request with the checked account id in its state (and never one from elsewhere)."""
        state = {k: v for k, v in (scope.get("state") or {}).items() if k != "user_id"}
        if user:
            state["user_id"] = user
        return {**scope, "state": state}

    @staticmethod
    async def _refuse(scope, send, status: int, detail: str):
        """Refused before the backend sees the request, so it is written in the security log from here."""
        await run_in_threadpool(app.state.security_log.write, f"{scope['method']} {scope['path']}", status, detail)
        body = json.dumps({"detail": detail}).encode()
        await send({"type": "http.response.start", "status": status, "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())]})
        await send({"type": "http.response.body", "body": body})


# The order matters: the middleware added last runs first. CORS goes outside the lock, so a browser's preflight is answered and a refusal
# still carries the CORS headers (the page can then read why it was refused).
app.add_middleware(SignInLock)
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=False,  # the site sends no cookies; with False the "*" above is allowed by browsers
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Last-Event-ID", "Authorization"],
    max_age=600,
)
