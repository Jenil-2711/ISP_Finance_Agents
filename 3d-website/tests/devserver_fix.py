"""The new site on the odd-case server: the real app with the rigged model of scripts/serve_fixtures.py (B0002 wrong verdict, B0003 Planner down once,
B0006 Monitor down once, B0008 the Explainer writes its own figures; anyone else behaves normally). LP_CAP sets a tiny cost cap, LP_DELAY slows every model call.
The repository is not changed; this only imports the fixture script's model."""

import os
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests" / "workflow"))

from fastapi.staticfiles import StaticFiles  # noqa: E402
import serve_fixtures as fx  # noqa: E402
from loanpilot.backend.app import create_app  # noqa: E402
from loanpilot.service import LoanPilotService  # noqa: E402

fx.ModeModel.DELAY = float(os.environ.get("LP_DELAY", "0") or 0)
svc = LoanPilotService()
cap = os.environ.get("LP_CAP")
app = create_app(data_dir=os.environ["LOANPILOT_DATA_DIR"], svc=svc, client_factory=lambda: fx.ModeModel(svc), mode="demo",
                 cap_per_run=Decimal(cap) if cap else None)
app.router.routes[:] = [r for r in app.router.routes if getattr(r, "path", None) not in ("/", "/upload")]
from placeholder_config import add_placeholder_config  # noqa: E402

add_placeholder_config(app, ROOT / "3d-website" / "site")  # the check tests the site before login is set up
app.mount("/", StaticFiles(directory=str(ROOT / "3d-website" / "site"), html=True), name="site")
