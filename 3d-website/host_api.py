"""The LoanPilot backend as an always-on web service (Render), so the website on Vercel works for anyone, with nothing to install.

It is `serve_site.py` (the real backend, unchanged, with the new site at "/") plus one thing: CORS, so a page served from another
address (the Vercel site) may call the API and open the live trace. The backend's own code is not changed.

Render runs it with (render.yaml at the repository root):
    python -m uvicorn host_api:app --app-dir 3d-website --host 0.0.0.0 --port $PORT

LOANPILOT_ALLOWED_ORIGINS   the web addresses allowed to call the API, comma-separated, for example "https://loanpilot.vercel.app".
                            Not set, or "*": any address. The API has no login of its own (the Supabase login decides who sees the
                            pages, not who may call the API), so this is a courtesy, not a lock. No cookies are ever accepted.
"""

import os

from fastapi.middleware.cors import CORSMiddleware

from serve_site import app

origins = [o.strip().rstrip("/") for o in (os.environ.get("LOANPILOT_ALLOWED_ORIGINS") or "*").split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=False,  # the site sends no cookies; with False the "*" above is allowed by browsers
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Last-Event-ID"],
    max_age=600,
)
