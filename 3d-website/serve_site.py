"""Run the new 3D website on this computer, on top of the real LoanPilot backend (unchanged).

From the repository root:
    pip install -e ".[dev,web,mcp,ocr]"        (once; drop ,ocr on Python 3.14 or newer)
    python3 -m uvicorn serve_site:app --app-dir 3d-website --port 8000
Then open http://127.0.0.1:8000/

The backend's own "/" and "/upload" pages are replaced in this app only (the repository's code is not changed): the new site is served at "/",
the old site stays at "/classic" as the fallback, and the old "/upload" address opens the new upload screen. Every /api route is the backend's own.
The live AI is chosen as before: LOANPILOT_PROVIDER=gemini and GEMINI_API_KEY (see Project-architechture/gemini-live-ai/TESTING-GUIDE.md); with no key, the labelled demo model.

The login check (src/loanpilot/backend/login_guard.py): set LOANPILOT_SUPABASE_URL and LOANPILOT_SUPABASE_PUBLISHABLE_KEY (the same two values as
site/js/config.js) and every /api call except /api/health then needs a signed-in person. Leave both unset to keep it off, as on a laptop.
"""

from pathlib import Path

from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from loanpilot.backend.app import WEB, create_app
from loanpilot.backend.login_guard import require_login_from_environment

SITE = Path(__file__).resolve().parent / "site"

app = create_app()
app.router.routes[:] = [r for r in app.router.routes if getattr(r, "path", None) not in ("/", "/upload")]
require_login_from_environment(app)


@app.get("/classic", response_class=HTMLResponse)
def classic() -> str:
    """The old website, untouched: the fallback."""
    return (WEB / "index.html").read_text(encoding="utf-8")


@app.get("/classic/upload", response_class=HTMLResponse)
def classic_upload() -> str:
    return (WEB / "confirm.html").read_text(encoding="utf-8")


@app.get("/upload", response_class=HTMLResponse)
def upload_redirect() -> str:
    return '<!doctype html><meta http-equiv="refresh" content="0; url=/#/upload"><a href="/#/upload">Upload a letter</a>'


app.mount("/", StaticFiles(directory=SITE, html=True), name="site")
