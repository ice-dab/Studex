#!/usr/bin/env python3
# M7r: hscroll + console-error halaman lain yang terkena token radius (settings, history) 390/1440.
import os, json, time
from playwright.sync_api import sync_playwright
BASE = "https://situdex.space"
D = os.path.expanduser("~/.hermes/cache/scratch/situdex-e2e-prod-20261204")
EMAIL, PW = open(f"{D}/creds.tmp").read().split()
out = []
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    for w in (390, 1440):
        ctx = b.new_context(viewport={"width": w, "height": 844})
        pg = ctx.new_page(); pg.set_default_timeout(30000)
        errs = []
        pg.on("console", lambda m: errs.append(m.text[:150]) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append("PAGEERR" + str(e)[:150]))
        pg.goto(BASE + "/login", wait_until="networkidle")
        pg.locator("input[type=email], input[type=text]").first.fill(EMAIL)
        pg.locator("input[type=password]").first.fill(PW)
        pg.get_by_role("button", name="Sign in").click()
        pg.wait_for_load_state("networkidle"); time.sleep(1.5)
        for path in ("/settings", "/history", "/tools/research"):
            pg.goto(BASE + path, wait_until="networkidle", timeout=45000); time.sleep(1.5)
            radii = pg.evaluate("""() => [...new Set([...document.querySelectorAll('main [class*=\"rounded-\"], .v2-card, .v2-btn, .v2-chip')].map(e => getComputedStyle(e).borderRadius))].slice(0,10)""")
            out.append(dict(w=w, path=path, hscroll=pg.evaluate("document.documentElement.scrollWidth") > w,
                            sw=pg.evaluate("document.documentElement.scrollWidth"), radii=radii, errs=errs[:2]))
        ctx.close()
    b.close()
for r in out: print(json.dumps(r))
