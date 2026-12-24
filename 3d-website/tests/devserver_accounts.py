"""devserver.py with test accounts: "Bearer test-user-<name>" stands for a checked login, as host_api.py's SignInLock sets it after asking Supabase, and a
POST without one is refused, as on the hosted site. For check_own_account.js (a person's own page, and the demo without a login; D-085)."""

import json

from devserver import app  # noqa: F401


class TestAccounts:
    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            auth = dict(scope["headers"]).get(b"authorization", b"").decode("latin-1")
            user = auth[7:] if auth.startswith("Bearer test-user-") else ""
            if scope["method"] == "POST" and not user:
                body = json.dumps({"detail": "Please sign in first: starting a case, reading a letter and deciding need your LoanPilot account."}).encode()
                await send({"type": "http.response.start", "status": 401, "headers": [(b"content-type", b"application/json")]})
                await send({"type": "http.response.body", "body": body})
                return
            if user:
                scope = {**scope, "state": {**(scope.get("state") or {}), "user_id": user}}
        await self.inner(scope, receive, send)


app.add_middleware(TestAccounts)
