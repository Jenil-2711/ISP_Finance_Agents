"""Local test server for the new 3D website: the real LoanPilot backend (unchanged) plus the new site's files.

    LOANPILOT_DATA_DIR=... python3 -m uvicorn devserver:app --app-dir 3d-website/tests --port 8900   (run_check.sh starts it for you)

The backend's own "/" and "/upload" pages are taken out of this test app only (the repo is not changed), the new site is served at "/",
and the old site stays reachable at "/classic" for comparison. Every /api route is the backend's own.
"""

import os
from pathlib import Path

from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from loanpilot.backend.app import WEB, create_app
from placeholder_config import add_placeholder_config

SITE = Path(__file__).resolve().parents[1] / "site"

app = create_app()
app.router.routes[:] = [r for r in app.router.routes if getattr(r, "path", None) not in ("/", "/upload")]


@app.get("/classic", response_class=HTMLResponse)
def classic() -> str:
    return (WEB / "index.html").read_text(encoding="utf-8")


@app.get("/classic/upload", response_class=HTMLResponse)
def classic_upload() -> str:
    return (WEB / "confirm.html").read_text(encoding="utf-8")


@app.get("/upload")
def upload_redirect():
    # the old address of screen 9 opens the new upload route
    return HTMLResponse('<!doctype html><meta http-equiv="refresh" content="0; url=/#/upload"><a href="/#/upload">Upload a letter</a>')


add_placeholder_config(app, SITE)  # the check tests the site before login is set up
app.mount("/", StaticFiles(directory=SITE, html=True), name="site")
