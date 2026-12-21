"""The test servers give out js/config.js with the Supabase values set back to PASTE-HERE.

The browser check (check_site.js) tests the site as it is before login is set up: the "Login is not set up yet" notice and the preview
without login, so it needs no Supabase account and no network. The real config.js, with the team's project URL and publishable key, is
what Vercel deploys; only these test servers swap the two values. The server address is not touched (on localhost it is the local backend).
"""

import re
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import Response

SUPABASE = re.compile(r"(SUPABASE_URL|SUPABASE_PUBLISHABLE_KEY):\s*'[^']*'")


def placeholder_config(site: Path) -> str:
    return SUPABASE.sub(lambda m: f"{m.group(1)}: 'PASTE-HERE'", (site / "js" / "config.js").read_text(encoding="utf-8"))


def add_placeholder_config(app: FastAPI, site: Path) -> None:
    """Call before the site is mounted at "/", so this route is found first."""

    @app.get("/js/config.js")
    def config_js() -> Response:
        return Response(placeholder_config(site), media_type="text/javascript", headers={"Cache-Control": "no-cache"})
