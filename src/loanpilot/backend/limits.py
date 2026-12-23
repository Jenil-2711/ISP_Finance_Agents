"""How much one signed-in person may start in a day, so nobody can use up the AI's shared 500 requests alone.

The day is the AI's own: it starts when Gemini's daily limit resets (midnight Pacific time, 13:30 in India). Counted in the case store, so a restart
does not forget. Only signed-in people are counted: a laptop with no login has one user, and the AI's daily limit still holds there.
"""

import os
from datetime import datetime

from ..gemini import QUOTA_DAY_ZONE

DEFAULTS = {"cases": 25, "letters": 25, "news": 3}  # a case uses about 5 to 10 requests, a letter about 2, a news replay or check up to 60
SETTINGS = {"cases": "LOANPILOT_CASES_PER_PERSON", "letters": "LOANPILOT_LETTERS_PER_PERSON", "news": "LOANPILOT_NEWS_CHECKS_PER_PERSON"}
WHAT = {"cases": "started or resumed {n} cases", "letters": "read {n} letters", "news": "run the news check {n} times"}
LETTER_ROUTES = ("/api/read", "/api/read-pages", "/api/read-text", "/api/read-sample/", "/api/demo/")


class DayLimits:
    def __init__(self, store, today=None):
        self.store = store
        self.today = today or (lambda: datetime.now(QUOTA_DAY_ZONE).date().isoformat())
        self.limits = {kind: int(os.environ.get(name) or DEFAULTS[kind]) for kind, name in SETTINGS.items()}

    def take(self, kind: str, user: str | None) -> str:
        """Count one use. Returns "" if it is allowed, or the reason it is not, in words for the person. 0 in the settings means no limit."""
        limit = self.limits[kind]
        if not user or limit <= 0 or self.store.count_use(self.today(), user, kind, limit):
            return ""
        return f"You have {WHAT[kind].format(n=limit)} today, the most for one person, so that everyone can use the AI. It starts again at 13:30 India time."

    def give_back(self, kind: str, user: str | None) -> None:
        """The request was refused for another reason, so it does not count."""
        if user:
            self.store.uncount_use(self.today(), user, kind)


class LetterLimit:
    """Plain ASGI: a signed-in person's letters are counted before the Document Reader's own routes see them."""

    def __init__(self, inner, limits: DayLimits):
        self.inner, self.limits = inner, limits

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["method"] == "POST" and any(scope["path"] == r or (r.endswith("/") and scope["path"].startswith(r)) for r in LETTER_ROUTES):
            from starlette.concurrency import run_in_threadpool
            from starlette.responses import JSONResponse

            no = await run_in_threadpool(self.limits.take, "letters", (scope.get("state") or {}).get("user_id"))
            if no:
                return await JSONResponse({"detail": no}, status_code=429)(scope, receive, send)
        return await self.inner(scope, receive, send)
