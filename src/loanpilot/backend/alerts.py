"""Tell the team when attacks repeat. One refused try is ordinary; several in a few minutes is somebody trying.

Every refusal passes through the security log (security_log.py); the ones that look like an attack are counted here. At THRESHOLD of them within
WINDOW an alert is made, then none for QUIET. An alert always goes to the server's own output (Render's log page, "SECURITY ALERT") and into the
security log, and, if LOANPILOT_ALERT_WEBHOOK is set, to a Slack or Discord channel. It holds counts and reasons only: never an account id, never what was sent.
"""

import json
import os
import re
import threading
import time
from collections import Counter, deque

THRESHOLD, WINDOW, QUIET = 5, 10 * 60, 60 * 60
ATTACK = re.compile(r"orders|blocked|news move cannot be given|started this case can decide|PIN is not right|wrong PINs|not valid\. Please sign in", re.I)


def looks_like_an_attack(status: int, reason: str) -> bool:
    return bool(ATTACK.search(reason))


def post(url: str, text: str) -> None:
    import urllib.request

    req = urllib.request.Request(url, data=json.dumps({"content": text} if "discord" in url else {"text": text}).encode("utf-8"),
                                 headers={"Content-Type": "application/json", "User-Agent": "LoanPilot"}, method="POST")
    with urllib.request.urlopen(req, timeout=10):
        pass


class Alerts:
    def __init__(self, record, webhook: str | None = None, clock=time.monotonic, send=post):
        """`record(text)` writes the alert into the security log."""
        self.record, self.clock, self.send = record, clock, send
        self.webhook = webhook if webhook is not None else (os.environ.get("LOANPILOT_ALERT_WEBHOOK") or "").strip()
        if self.webhook and not self.webhook.startswith("https://"):
            raise ValueError("LOANPILOT_ALERT_WEBHOOK must start with https://")
        self._seen: deque = deque()
        self._quiet_until, self._lock = float("-inf"), threading.Lock()

    def saw(self, status: int, reason: str) -> str:
        """Count one refusal. Returns the alert if this one made it, else ""."""
        if not looks_like_an_attack(status, reason):
            return ""
        now = self.clock()
        with self._lock:
            self._seen.append((now, re.sub(r"\s*\(.*", "", reason)[:80]))
            while self._seen and now - self._seen[0][0] > WINDOW:
                self._seen.popleft()
            if len(self._seen) < THRESHOLD or now < self._quiet_until:
                return ""
            self._quiet_until = now + QUIET
            kinds = Counter(r for _, r in self._seen).most_common(3)
            n = len(self._seen)
        text = f"SECURITY ALERT: {n} refused attacks on LoanPilot in {WINDOW // 60} minutes. " + "; ".join(f"{c} x {r}" for r, c in kinds) + ". See scripts/show_security_log.py."
        print(text, flush=True)
        self.record(text)
        if self.webhook:
            threading.Thread(target=self._send, args=(text,), name="alert", daemon=True).start()
        return text

    def _send(self, text: str) -> None:
        try:
            self.send(self.webhook, text)
        except Exception as exc:  # the address is a secret of its own: never printed
            print(f"security alert: the message could not be sent ({type(exc).__name__}); it is in the security log", flush=True)
