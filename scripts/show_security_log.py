"""Show what the backend refused: a login, a decision, an order to the AI, a fake news move, a bad request.

    python scripts/show_security_log.py [how many, 50]
    python scripts/show_security_log.py --run [how many]      (what the agents did: the run log, on the hosted backend's database)

Reads the same store as the app: LOANPILOT_DATABASE_URL (the hosted backend's database) if set, else the file in LOANPILOT_DATA_DIR (.loanpilot).
"""

import os
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from loanpilot.workflow.sqlite_store import open_store  # noqa: E402


def main() -> int:
    folder = Path(os.environ.get("LOANPILOT_DATA_DIR") or ".loanpilot")
    if not os.environ.get("LOANPILOT_DATABASE_URL") and not (folder / "loanpilot.db").exists():
        print(f"no log yet: {folder / 'loanpilot.db'} does not exist (start the app first, or set LOANPILOT_DATA_DIR)")
        return 1
    args = [a for a in sys.argv[1:] if a != "--run"]
    many = int(args[0]) if args else 50
    if "--run" in sys.argv:
        for r in reversed(open_store(folder).run_log(many)):
            print(f"{r['at'][:19].replace('T', ' ')}  {r['run_id']}  {r['skill']}  {r['status']}")
        return 0
    rows = open_store(folder).refusals(many)
    for r in rows:
        who = f"account {r['user_id'][:8]}" if r["user_id"] else "not signed in"
        print(f"{r['at'][:19].replace('T', ' ')}  {r['status']}  {r['route']}  [{who}]  {r['reason']}")
    print(f"\n{len(rows)} refusals shown. By route: " + (", ".join(f"{k} ({n})" for k, n in Counter(r["route"].split("/")[2] if r["route"].count("/") > 1 else r["route"] for r in rows).most_common(6)) or "none"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
