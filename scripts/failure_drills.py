"""The failure drills of the plan (section 9, 23 Dec): break a REAL server on purpose and check what the person sees.

    python scripts/failure_drills.py            (about a minute; needs the web extra; no key, no internet)

Each drill starts its own server on a free port with a throwaway data folder, and stops it again. The AI's failures are played by a small fake
Gemini on this computer, so the real Gemini client, fallback, pause and hand-over run, and nothing is sent anywhere.
Exit code 0 only if every check passes.
"""

import json
import os
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FAKE_KEY = "drill-" + "key-" + "that-is-not-real-0000"
OFFER = {"event_type": "new_offer", "borrower_id": "B0001", "loan_id": "LN00001", "detail": {}}
RATE = {"event_type": "rate_change", "borrower_id": "B0005", "loan_id": "LN00005", "detail": {"effective_date": "2026-12-04"}}
results: list[tuple[str, bool, str]] = []
lock = threading.Lock()
direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # to our own servers: never through a proxy


def note(drill: str, ok: bool, what: str, extra: object = "") -> None:
    with lock:
        results.append((drill, bool(ok), what))
        print(f"{'PASS' if ok else 'FAIL'}  {drill}: {what}" + ("" if ok else f"  -> {str(extra)[:300]}"), flush=True)


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class FakeGemini(BaseHTTPRequestHandler):
    def do_POST(self):  # noqa: N802
        self.rfile.read(int(self.headers.get("content-length") or 0))
        status, error = {
            "/badkey": (400, {"message": "API key not valid. Please pass a valid API key."}),
            "/daily": (429, {"message": "quota", "details": [{"violations": [{"quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier"}]}]}),
            "/nonsense": (200, None),
        }[self.path]
        body = json.dumps({"error": error} if error else {"candidates": [{"content": {"parts": [{"text": "The loan costs Rs 12,345."}]}, "finishReason": "STOP"}]}).encode()
        self.send_response(status)
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


class Server:
    """One real server process. `gemini`: the address the real Gemini client is pointed at."""

    def __init__(self, data: Path, gemini: str = "", fixture: list[str] | None = None, **env):
        self.port, self.data = free_port(), data
        clean = {k: v for k, v in os.environ.items() if not k.startswith(("LOANPILOT_", "GEMINI_", "ANTHROPIC_"))}
        clean["PYTHONPATH"] = os.pathsep.join([str(ROOT / "src"), clean.get("PYTHONPATH", "")])
        if fixture is not None:
            cmd = [sys.executable, str(ROOT / "scripts" / "serve_fixtures.py"), "--port", str(self.port), "--data", str(data), *fixture]
        else:
            code = "import uvicorn, loanpilot.gemini as g\n"
            if gemini:
                code += f"g.GeminiClient.url = property(lambda self: {gemini!r})\n"
            code += f"from loanpilot.backend.app import create_app\nuvicorn.run(create_app(news_loop=False), host='127.0.0.1', port={self.port}, log_level='warning')"
            cmd = [sys.executable, "-c", code]
        self.p = subprocess.Popen(cmd, env={**clean, "LOANPILOT_DATA_DIR": str(data), **env}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(240):
            try:
                self.get("/api/health")
                return
            except OSError:
                time.sleep(0.25)
        raise RuntimeError("the server did not start")

    def ask(self, path: str, body=None, raw: bytes | None = None) -> tuple[int, dict]:
        data = raw if raw is not None else json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", data=data, headers={"content-type": "application/json"})
        try:
            with direct.open(req, timeout=60) as r:
                text = r.read().decode()
                return r.status, json.loads(text) if text.startswith(("{", "[")) else {"text": text}
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode() or "{}")

    def get(self, path: str) -> dict:
        return self.ask(path)[1]

    def run(self, event: dict) -> dict:
        return self.settle(self.ask("/api/events", event)[1]["case_id"])

    def settle(self, case_id: str) -> dict:
        for _ in range(400):
            d = self.get(f"/api/cases/{case_id}")
            if not d["running"] and d["case"]["state"] not in ("new", "analysing"):
                return d
            time.sleep(0.15)
        raise RuntimeError(f"{case_id} did not settle")

    def stop(self, hard: bool = False) -> None:
        self.p.send_signal(signal.SIGKILL if hard else signal.SIGTERM)
        self.p.wait(20)

    def key_is_nowhere(self) -> bool:
        files = b"".join(f.read_bytes() for f in self.data.rglob("*") if f.is_file())
        return FAKE_KEY.encode() not in files and FAKE_KEY not in json.dumps(self.get("/api/health"))


def gemini_env() -> dict:
    return {"LOANPILOT_PROVIDER": "gemini", "GEMINI_API_KEY": FAKE_KEY}


def ai_down(tmp: Path, fake: str) -> None:
    s = Server(tmp, f"http://127.0.0.1:{free_port()}/", **gemini_env())  # nothing listens there
    d = s.run(OFFER)
    note("AI down", d["case"]["state"] == "waiting_for_approval" and d["mode"] == "demo", "the case still reaches the person, on the demo model", d["case"]["state"])
    note("AI down", "could not be reached" in (d["extra"].get("ai") or {}).get("fallback", ""), "the case says why the live AI was not used", d["extra"].get("ai"))
    note("AI down", s.key_is_nowhere(), "the key is in no file and on no page")
    s.stop()


def invalid_key(tmp: Path, fake: str) -> None:
    s = Server(tmp, fake + "/badkey", **gemini_env())
    d = s.run(OFFER)
    note("Invalid key", d["case"]["state"] == "waiting_for_approval" and "refused" in d["extra"]["ai"]["fallback"], "the demo model answers and the case says the key was refused", d["extra"].get("ai"))
    note("Invalid key", "refused" in (s.get("/api/health")["fallback"] or ""), "the footer's health check says so too", s.get("/api/health"))
    note("Invalid key", s.key_is_nowhere(), "the key is in no file and on no page")
    s.stop()


def daily_limit(tmp: Path, fake: str) -> None:
    s = Server(tmp, fake + "/daily", **gemini_env())
    d = s.run(OFFER)
    note("AI's daily limit", d["case"]["state"] == "paused" and d["extra"]["paused"]["checkpoint_id"], "the case pauses with a checkpoint, never another model", d["case"]["state"])
    r = s.ask("/api/read-sample/SL0001", {})[1]
    note("AI's daily limit", "used up" in r["handover"]["reason"] and r["handover"]["resets_at"], "a letter is not read by a stand-in; it says when to try again", r)
    s.stop()


def ai_nonsense(tmp: Path, fake: str) -> None:
    s = Server(tmp, fake + "/nonsense", **gemini_env())
    d = s.run(RATE)
    note("AI answers nonsense", d["case"]["state"] == "handed_over" and d["case"]["proposal"] is None, "no proposal is made from it; a person is asked", d["case"]["state"])
    note("AI answers nonsense", "12,345" not in json.dumps(d["extra"].get("handover")), "its invented figure is not in the hand-over")
    s.stop()


def cost_cap(tmp: Path, fake: str) -> None:
    s = Server(tmp, LOANPILOT_COST_CAP_PER_RUN="0.00003")
    d = s.run(OFFER)
    h = d["extra"].get("handover") or {}
    note("Cost cap", d["case"]["state"] == "handed_over" and "cost cap" in h.get("reason", "") and h.get("checkpoint_id"), "the case stops, says why and saves a checkpoint", h)
    s.stop()


def bad_files(tmp: Path, fake: str) -> None:
    s = Server(tmp)
    letter = next((ROOT / "data" / "v1.1" / "letters").glob("*.pdf")).read_bytes()
    for what, body in (("a corrupt PDF", b"%PDF-1.7 broken" + bytes(2000)), ("half a PDF", letter[:len(letter) // 2]), ("an empty file", b""), ("a broken picture", b"\x89PNG\r\n\x1a\n" + bytes(500)),
                       ("a 16 MB file", b"A" * 16 * 1024 * 1024)):
        code, r = s.ask("/api/read", raw=body)
        note("Bad files", code == 200 and (r.get("handover") or {}).get("needed"), f"{what} is handed over with what to do next", (code, r))
    note("Bad files", s.ask("/api/read", raw=letter)[1].get("can_confirm"), "a good letter is still read afterwards")
    s.stop()


def restart(tmp: Path, fake: str) -> None:
    s = Server(tmp, fixture=["--delay", "0.6"])
    done = s.run({**OFFER, "borrower_id": "B0004", "loan_id": "LN00004"})["case"]["case_id"]
    case_id = s.ask("/api/events", OFFER)[1]["case_id"]
    time.sleep(1.5)
    note("Restart in the middle", s.get(f"/api/cases/{case_id}")["running"], "the case is running when the server is killed (kill -9)")
    s.stop(hard=True)
    s = Server(tmp, fixture=[])
    d = s.get(f"/api/cases/{case_id}")
    note("Restart in the middle", d["case"]["state"] == "handed_over" and "stopped" in d["extra"]["handover"]["reason"], "after the restart it is handed over and says so", d["case"]["state"]) if d["extra"].get("handover") else \
        note("Restart in the middle", d["case"]["state"] == "handed_over" and "stopped" in d["case"]["history"][-1]["note"], "after the restart it is handed over and says so", d["case"])
    s.ask(f"/api/cases/{case_id}/resume", {})
    note("Restart in the middle", s.settle(case_id)["case"]["state"] == "waiting_for_approval", "Resume finishes it")
    note("Restart in the middle", s.get(f"/api/cases/{done}")["case"]["state"] == "waiting_for_approval", "a case finished before the kill is untouched")
    s.stop()


def no_internet(tmp: Path, fake: str) -> None:
    dead = f"http://127.0.0.1:{free_port()}"
    s = Server(tmp, HTTP_PROXY=dead, HTTPS_PROXY=dead, http_proxy=dead, https_proxy=dead)
    note("No internet", all("<html" in s.get(p)["text"].lower() for p in ("/", "/upload")), "the pages open")
    d = s.run(RATE)
    note("No internet", d["case"]["state"] == "waiting_for_approval", "a case runs to the approval")
    note("No internet", s.ask(f"/api/cases/{d['case']['case_id']}/decision", {"outcome": "approve"})[1]["case"]["state"] == "approved", "a decision is recorded")
    r = s.ask("/api/news/replay", {"planted": True})[1]
    note("No internet", r["notices"] and any("aimed at the AI" in x["why"] for x in r["dropped"]), "the recorded news replays and the planted article is stopped", r)
    note("No internet", s.ask("/api/read-sample/SL0001", {})[1].get("can_confirm"), "a letter is read")
    s.stop()


DRILLS = (ai_down, invalid_key, daily_limit, ai_nonsense, cost_cap, bad_files, restart, no_internet)


def main() -> int:
    fake = ThreadingHTTPServer(("127.0.0.1", 0), FakeGemini)
    threading.Thread(target=fake.serve_forever, daemon=True).start()
    gate = threading.Semaphore(4)  # at most four servers at once

    def one(drill):
        with gate, tempfile.TemporaryDirectory(prefix="lp-drill-", ignore_cleanup_errors=True) as tmp:
            try:
                drill(Path(tmp), f"http://127.0.0.1:{fake.server_port}")
            except Exception as exc:  # a drill that cannot finish is a failed drill
                note(drill.__name__, False, "the drill could not finish", f"{type(exc).__name__}: {exc}")

    threads = [threading.Thread(target=one, args=(d,)) for d in DRILLS]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    bad = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(bad)}/{len(results)} checks passed in {len(DRILLS)} drills")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
