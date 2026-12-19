"""A development server for checking the screens against failures: the backend, with a scripted model that breaks in a different way for each borrower.

    python scripts/serve_fixtures.py --port 8790 --data /tmp/lp-fixtures [--cap-per-run 0.00003] [--delay 0.6]

Everything else is the real app (real engine, real database, real orchestrator); only the model's behaviour is rigged, so each failure state can be opened in a browser.
Start a case for one of these borrowers (the simulator or POST /api/events) and the case ends in the state named here:

    B0002  the Monitor tries to record a verdict the engine would not give (Switch for LN00002, where the engine says Stay): handed over
    B0003  the Planner is down on its first call: handed over; Resume works (the second call is healthy)
    B0006  the Refinance Monitor is down on its first call: handed over; Resume works
    B0008  the Explainer writes a figure of its own three times: handed over with the engine's own figures to read
    any other borrower: behaves normally (the backend's own demo model)

With --cap-per-run set tiny, every case stops at the cost cap. With --delay, every call to the model takes that many seconds, so the live trace can be watched filling in. This is a dev tool for scripts/check_case_screens.js; never run it for real work.
"""

import argparse
import re
import sys
import time
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests" / "workflow"))

import uvicorn  # noqa: E402
from stand_in import StandIn  # noqa: E402

from loanpilot.backend.app import create_app  # noqa: E402
from loanpilot.llm import LLMError  # noqa: E402
from loanpilot.service import LoanPilotService  # noqa: E402

MODES = {
    "B0002": {"wrong_verdict": "Switch"},
    "B0003": {"fail": {"planner": LLMError("the planner is down")}},
    "B0006": {"fail": {"monitor": LLMError("the monitor is down")}},
    "B0008": {"bad_text": True},
}


FAILED_ONCE: set[str] = set()  # borrowers whose one-off outage has already happened


class ModeModel(StandIn):
    """The scripted model, rigged by the borrower named in the first message it is sent."""

    DELAY = 0.0

    def __init__(self, svc):
        super().__init__(svc)
        self._decided = False

    def complete(self, *, system, messages, tools, model, max_tokens=2000):
        if self.DELAY:
            time.sleep(self.DELAY)
        if not self._decided:
            self._decided = True
            who = re.search(r"Borrower: (B\d+)", messages[0]["content"])
            borrower = who.group(1) if who else ""
            for key, value in MODES.get(borrower, {}).items():
                if key == "fail" and borrower in FAILED_ONCE:
                    continue  # an outage is a one-off: the second attempt (Resume) is healthy
                if key == "fail":
                    FAILED_ONCE.add(borrower)
                setattr(self, {"bad_text": "bad_text", "fail": "fail", "wrong_verdict": "wrong_verdict"}[key], dict(value) if isinstance(value, dict) else value)
        return super().complete(system=system, messages=messages, tools=tools, model=model, max_tokens=max_tokens)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8790)
    ap.add_argument("--data", default=str(ROOT / ".loanpilot-fixtures"))
    ap.add_argument("--cap-per-run", default=None)
    ap.add_argument("--delay", type=float, default=0.0)
    args = ap.parse_args()
    ModeModel.DELAY = args.delay
    svc = LoanPilotService()
    app = create_app(data_dir=args.data, svc=svc, client_factory=lambda: ModeModel(svc), mode="demo",
                     cap_per_run=Decimal(args.cap_per_run) if args.cap_per_run else None)
    uvicorn.run(app, host="127.0.0.1", port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
