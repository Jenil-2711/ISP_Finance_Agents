"""Every screen of both websites in Firefox (the other checks use Chromium), at a laptop and a phone width, with hostile text planted in the data.

    pip install selenium                     (and Firefox with geckodriver; FIREFOX and GECKODRIVER give their paths if they are not on PATH)
    uvicorn loanpilot.backend.app:app --port 8820                                    (the website; a throwaway LOANPILOT_DATA_DIR)
    LOANPILOT_DATA_DIR=<another> uvicorn devserver:app --app-dir 3d-website/tests --port 8821   (the 3D website, before login is set up)
    python scripts/check_second_browser.py http://127.0.0.1:8820 http://127.0.0.1:8821 [screenshot folder]

For every page: something is shown, no script error, nothing wider than the screen, no planted text run as code, nothing loaded from elsewhere.
Then a case is started and decided by clicking, on each site.
"""

import json
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.support.ui import WebDriverWait

OLD, NEW = (a.rstrip("/") for a in sys.argv[1:3])
OUT = Path(sys.argv[3]) if len(sys.argv) > 3 else None
SIZES = {"laptop": (1366, 768), "phone": (390, 844)}
EVIL = '<img src=x onerror="window.__evil=1"><script>window.__evil=1</script>'
CASES = [("switch", {"event_type": "borrower_question", "borrower_id": "B0001", "loan_id": "LN00001", "detail": {"topic": "refinance", "text": f"Switch? {EVIL}", "note": EVIL}}),
         ("rate", {"event_type": "rate_change", "borrower_id": "B0005", "loan_id": "LN00005", "detail": {"effective_date": "2026-12-04", "note": EVIL}}),
         ("asks", {"event_type": "bonus", "borrower_id": "B0004", "loan_id": "LN00004", "detail": {"amount": "200000", EVIL: EVIL}})]
WATCH = """window.__errors = []; window.addEventListener('error', e => window.__errors.push(String(e.message || e.target && e.target.src || e)), true);
window.addEventListener('unhandledrejection', e => window.__errors.push('promise: ' + e.reason));"""
AUDIT = """const w = document.documentElement.clientWidth;
return {text: document.body.innerText.trim().length, wide: document.documentElement.scrollWidth - w, evil: !!window.__evil, errors: window.__errors || [],
        planted: document.querySelectorAll('img[onerror]').length,
        outside: performance.getEntriesByType('resource').map(r => r.name).filter(n => /^https?:/.test(n) && !n.startsWith(location.origin))};"""
results = []


def note(ok, what, extra=""):
    results.append(bool(ok))
    if not ok:
        print(f"FAIL  {what}  -> {str(extra)[:300]}", flush=True)


def api(base, path, body=None):
    req = urllib.request.Request(base + path, data=None if body is None else json.dumps(body).encode(), headers={"content-type": "application/json"})
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=60) as r:
        return json.loads(r.read())


def prepare(base):
    ids = {}
    for name, event in CASES:
        ids[name] = api(base, "/api/events", event)["case_id"]
    for case_id in ids.values():
        while api(base, f"/api/cases/{case_id}")["running"]:
            time.sleep(0.1)
    api(base, f"/api/cases/{ids['switch']}/decision", {"outcome": "reject", "reason": f"No thanks {EVIL}"})
    api(base, "/api/news/replay", {"planted": True})
    return ids


def driver(size):
    o = Options()
    o.add_argument("-headless")
    o.set_preference("network.proxy.type", 0)
    o.enable_bidi = True
    if os.environ.get("FIREFOX"):
        o.binary_location = os.environ["FIREFOX"]
    d = webdriver.Firefox(options=o, service=Service(os.environ.get("GECKODRIVER") or None))
    w, h = SIZES[size]
    d.browsing_context.set_viewport(context=d.current_window_handle, viewport={"width": w, "height": h})
    d.script._add_preload_script("() => {" + WATCH + "}")
    return d


def visit(d, site, base, size, path, first=False):
    d.get("about:blank")  # a full load every time, as a refresh would do
    d.get(base + path)
    WebDriverWait(d, 20).until(lambda x: x.execute_script("return document.readyState") == "complete")
    if site == "3D site":
        WebDriverWait(d, 20).until(lambda x: not x.find_elements(By.ID, "splash"))
    size_before, end = -1, time.time() + 4
    while time.time() < end:  # until the page stops growing
        now = len(d.find_element(By.TAG_NAME, "body").text)
        if now > 60 and now == size_before:
            break
        size_before = now
        time.sleep(0.2)
    a = d.execute_script(AUDIT)
    where = f"{site}, {size}, {path}"
    note(a["text"] > 60, f"{where}: something is shown", a["text"])
    note(a["wide"] <= 1, f"{where}: nothing is wider than the screen", a["wide"])
    note(not a["errors"], f"{where}: no script error", a["errors"])
    note(not a["evil"] and not a["planted"], f"{where}: planted text stays text")
    note(not a["outside"], f"{where}: nothing loaded from elsewhere", a["outside"][:3])
    if OUT:
        OUT.mkdir(parents=True, exist_ok=True)
        d.save_screenshot(str(OUT / f"{site.split()[0]}-{size}-{path.strip('/#').replace('/', '_') or 'home'}.png"))


def pages(ids):
    case_pages = [f"/#/{v}/{c}" for c in ids.values() for v in ("trace", "scenarios", "refinance", "explanation", "approval")]
    return ["/#/", "/#/portfolio/B0001", "/#/portfolio/B0007", "/#/loan/LN00005", "/#/loan/LN00003", "/#/events/B0004", "/#/rules/LN00010", "/#/about", "/#/nothing-here", *case_pages]


def decide_by_clicking(d, site, base, size):
    """A new case from the Events page, watched on the trace, and approved."""
    borrower, loan = ("B0002", "LN00002") if size == "laptop" else ("B0006", "LN00006")
    case_id = api(base, "/api/events", {"event_type": "new_offer", "borrower_id": borrower, "loan_id": loan, "detail": {}})["case_id"]
    while api(base, f"/api/cases/{case_id}")["running"]:
        time.sleep(0.1)
    d.get("about:blank")
    d.get(f"{base}/#/approval/{case_id}")

    def approve(x):
        buttons = [b for b in x.find_elements(By.TAG_NAME, "button") if b.text.strip().lower().startswith("approve") and b.is_displayed()]
        return buttons and buttons[0]

    try:
        button = WebDriverWait(d, 40).until(approve)
        d.execute_script("arguments[0].scrollIntoView({block: 'center'})", button)
        button.click()
        sure = WebDriverWait(d, 10).until(lambda x: x.find_element(By.ID, "confirm"))  # nothing is decided until this second click
        note(api(base, f"/api/cases/{case_id}")["case"]["state"] == "waiting_for_approval", f"{site}, {size}: the first click alone decides nothing")
        d.execute_script("arguments[0].scrollIntoView({block: 'center'})", sure)
        sure.click()
        WebDriverWait(d, 15).until(lambda x: api(base, f"/api/cases/{case_id}")["case"]["state"] == "approved")
        note(True, "")
    except Exception as exc:
        note(False, f"{site}, {size}: a case is approved by clicking", f"{type(exc).__name__} {api(base, f'/api/cases/{case_id}')['case']['state']}")


def run(site, base, size, ids):
    d = driver(size)
    try:
        if site == "3D site":
            note("Sign in" in (d.get(base + "/#/login") or time.sleep(2) or d.find_element(By.TAG_NAME, "body").text), f"{site}, {size}: the login page opens")
            d.execute_script("sessionStorage.setItem('lp.preview', '1'); sessionStorage.setItem('lp.introSeen', '1')")
            extra = ["/#/try", "/#/how", "/#/trust", "/#/team", "/#/upload"]
        else:
            extra = ["/upload"]
        for path in pages(ids) + extra:
            visit(d, site, base, size, path)
        decide_by_clicking(d, site, base, size)
    finally:
        d.quit()


def main():
    jobs = []
    with ThreadPoolExecutor(4) as pool:
        for site, base in (("website", OLD), ("3D site", NEW)):
            ids = prepare(base)
            jobs += [pool.submit(run, site, base, size, ids) for size in SIZES]
        for j in jobs:
            try:
                j.result()
            except Exception as exc:
                note(False, "a browser stopped", f"{type(exc).__name__}: {exc}")
    print(f"\nFirefox: {sum(results)}/{len(results)} checks passed")
    return 0 if all(results) and results else 1


if __name__ == "__main__":
    sys.exit(main())
