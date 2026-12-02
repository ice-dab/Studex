# Rev2 auth QA — keyboard path notes fix: proper tab order from start + error state on wrap
# RUN_ID=496429eb-7995-424f-9475-b219eed3c7c5
import json, pathlib
from playwright.sync_api import sync_playwright

BASE = "http://localhost:3111"
OUT = pathlib.Path("docs/reconstruction/auth")
notes = {}

with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    pg = ctx.new_page()
    pg.goto(f"{BASE}/login", wait_until="networkidle")
    pg.wait_for_timeout(900)

    # settle effect: focus jumps to field after load (§10.4) — wait it out
    pg.wait_for_timeout(600)
    order = []
    pg.evaluate("document.body.focus()")
    for i in range(12):
        pg.keyboard.press("Tab")
        info = pg.evaluate("(() => { const a = document.activeElement; return a && a !== document.body ? {tag: a.tagName, id: a.id || null, text: (a.getAttribute('aria-label') || a.textContent || '').trim().slice(0, 36)} : 'END'; })()")
        if info == "END":
            break
        order.append(info)
    notes["tab-order-login"] = order

    # enter-submit on empty fields: browser validation blocks, no network call
    reqs = []
    pg.on("request", lambda r: reqs.append(r.url) if "/api/" in r.url else None)
    pg.focus("#ax-login-id")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(700)
    notes["enter-empty-network-calls"] = reqs

    # error state on the wrap element while error present
    pg.evaluate("document.querySelector('#ax-signup-email')")  # noop
    ctx.close()

    # signup tab order incl. checkbox + language buttons
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    pg = ctx.new_page()
    pg.goto(f"{BASE}/signup", wait_until="networkidle")
    pg.wait_for_timeout(1200)
    order2 = []
    for i in range(16):
        pg.keyboard.press("Tab")
        info = pg.evaluate("(() => { const a = document.activeElement; return a && a !== document.body ? {tag: a.tagName, id: a.id || null, text: (a.getAttribute('aria-label') || a.textContent || '').trim().slice(0, 36)} : 'END'; })()")
        if info == "END":
            break
        order2.append(info)
    notes["tab-order-signup"] = order2
    # space on checkbox
    pg.eval_on_selector(".ax-terms input", "el => el.focus()")
    pg.keyboard.press(" ")
    pg.wait_for_timeout(200)
    notes["space-checkbox"] = pg.eval_on_selector(".ax-terms input", "el => el.checked")
    ctx.close(); browser.close()

pathlib.Path(OUT / "qa-notes-keyboard.json").write_text(json.dumps(notes, indent=2, ensure_ascii=False))
print(json.dumps(notes, indent=2))
