"""The login check: when it is switched on, the API answers only people signed in to the website (Supabase Auth).

Why: the website's login decides who sees the pages, but without this anyone who finds the backend's address could start cases and spend the
AI's allowance. With the check on, every /api call must carry the person's Supabase access token:
  * in the header `Authorization: Bearer <token>` (every ordinary call), or
  * as `?access_token=<token>` on the live trace only, because a browser's EventSource cannot send headers.

The token is checked by asking Supabase who it belongs to (GET <project>/auth/v1/user), which works for both kinds of signing key and needs no
secret: only the project's URL and its publishable key, the same two values the website already shows. An answer is remembered for a few
minutes so a busy page does not ask Supabase on every call.

Switched on by the environment: LOANPILOT_SUPABASE_URL and LOANPILOT_SUPABASE_PUBLISHABLE_KEY. With neither set it is off, so the laptop and
every test keep working as before; with only one set the app refuses to start, so a half-made setting can never leave the API open by mistake.
/api/health stays open: it says only whether the server is up, and the website uses it to show that.
"""

from __future__ import annotations

import json
import os
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Callable

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

OPEN_PATHS = frozenset({"/api/health"})
STREAM_SUFFIX = "/stream"  # only the live trace may carry the token in the address
REMEMBER_SECONDS = 300.0
TIMEOUT_SECONDS = 5.0

SIGN_IN = "Please sign in to use LoanPilot."
SIGN_IN_AGAIN = "Your sign-in has expired or is not valid. Please sign in again."
LOGIN_DOWN = "The login service could not be reached, so nothing was done. Please try again in a moment."


class LoginServiceDown(Exception):
    """Supabase could not be asked; the call is refused (never let through) and the person is told to try again."""


def supabase_checker(url: str, publishable_key: str, *, timeout: float = TIMEOUT_SECONDS) -> Callable[[str], bool]:
    """A function that says whether a token belongs to a signed-in person of this Supabase project."""
    endpoint = url.rstrip("/") + "/auth/v1/user"

    def check(token: str) -> bool:
        req = urllib.request.Request(endpoint, headers={"apikey": publishable_key, "Authorization": f"Bearer {token}"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as res:
                body = json.loads(res.read() or b"{}")
                return bool(body.get("id"))
        except urllib.error.HTTPError as exc:
            if exc.code in (401, 403):
                return False
            raise LoginServiceDown(f"Supabase answered {exc.code}") from exc
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            raise LoginServiceDown(str(exc)) from exc

    return check


def settings_from_environment(env=None) -> tuple[str, str] | None:
    """(url, publishable key) when the check should be on, None when it is off; a half-made setting is an error."""
    env = os.environ if env is None else env
    url = (env.get("LOANPILOT_SUPABASE_URL") or "").strip()
    key = (env.get("LOANPILOT_SUPABASE_PUBLISHABLE_KEY") or "").strip()
    if not url and not key:
        return None
    if not url or not key:
        raise RuntimeError("the login check needs both LOANPILOT_SUPABASE_URL and LOANPILOT_SUPABASE_PUBLISHABLE_KEY (or neither, to leave it off)")
    if key.startswith("sb_secret_") or "service_role" in key:
        raise RuntimeError("LOANPILOT_SUPABASE_PUBLISHABLE_KEY must be the publishable key, never the secret key")
    return url, key


def token_of(request: Request) -> str | None:
    header = request.headers.get("authorization") or ""
    if header[:7].lower() == "bearer " and header[7:].strip():
        return header[7:].strip()
    if request.url.path.endswith(STREAM_SUFFIX):
        return request.query_params.get("access_token") or None
    return None


def require_login(app: FastAPI, check: Callable[[str], bool], *, remember: float = REMEMBER_SECONDS, clock: Callable[[], float] = time.monotonic) -> None:
    """Make every /api call except the open ones need a signed-in person. `check` is supabase_checker(...) or a test's stand-in."""
    known: dict[str, float] = {}  # token -> when it was last confirmed
    lock = threading.Lock()
    app.state.login_required = True

    def confirmed(token: str) -> bool:
        now = clock()
        with lock:
            seen = known.get(token)
            if seen is not None and now - seen < remember:
                return True
        if not check(token):
            return False
        with lock:
            if len(known) > 10_000:  # a long Expo day: forget the oldest half rather than grow without end
                for t, _ in sorted(known.items(), key=lambda kv: kv[1])[: len(known) // 2]:
                    known.pop(t, None)
            known[token] = now
        return True

    @app.middleware("http")
    async def login_guard(request: Request, call_next):
        path = request.url.path
        if not path.startswith("/api/") or path in OPEN_PATHS or request.method == "OPTIONS":
            return await call_next(request)
        token = token_of(request)
        if not token:
            return JSONResponse({"detail": SIGN_IN}, status_code=401)
        try:
            ok = await run_in_threadpool(confirmed, token)  # asking Supabase must not hold up every other request
        except LoginServiceDown:
            return JSONResponse({"detail": LOGIN_DOWN}, status_code=503)
        if not ok:
            return JSONResponse({"detail": SIGN_IN_AGAIN}, status_code=401)
        return await call_next(request)


def require_login_from_environment(app: FastAPI, env=None) -> bool:
    """Switch the check on if the environment says so. Returns whether it is on."""
    settings = settings_from_environment(env)
    app.state.login_required = bool(settings)
    if settings:
        require_login(app, supabase_checker(*settings))
    return bool(settings)
