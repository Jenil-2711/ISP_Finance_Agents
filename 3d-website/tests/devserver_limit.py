"""The new site on a server whose AI has a tiny daily limit (D-066): the real app, with the demo model behind the stand-in free tier of
tests/workflow/test_pause_and_continue.py, which answers LP_LEFT requests and then raises the daily-limit error, as Gemini's client does.

POST /test/new-day plays midnight: the limit resets and the app's own resumer continues every paused case. That route exists only in this
test server, never in the real backend. The repository is not changed.
"""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests" / "workflow"))

from fastapi.staticfiles import StaticFiles  # noqa: E402
from test_pause_and_continue import FreeTier  # noqa: E402
from loanpilot.backend.app import create_app  # noqa: E402
from loanpilot.service import LoanPilotService  # noqa: E402
from placeholder_config import add_placeholder_config  # noqa: E402

svc = LoanPilotService()
tier = FreeTier(svc, int(os.environ.get("LP_LEFT", "0")))
app = create_app(data_dir=os.environ["LOANPILOT_DATA_DIR"], svc=svc, client_factory=tier.client, mode="live", resume_every=0)
app.router.routes[:] = [r for r in app.router.routes if getattr(r, "path", None) not in ("/", "/upload")]


@app.post("/test/new-day")
def new_day():
    tier.reset()
    return {"continued": app.state.resume_paused(), "asked_so_far": tier.asked}


add_placeholder_config(app, ROOT / "3d-website" / "site")
app.mount("/", StaticFiles(directory=str(ROOT / "3d-website" / "site"), html=True), name="site")
