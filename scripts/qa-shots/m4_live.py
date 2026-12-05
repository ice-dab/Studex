#!/usr/bin/env python3
# M4 live: login situdex.space, screenshot halaman bekas AppShell 390/768/1440, cek error konsol + scroll horizontal.
# RUN_ID=0f727129-fcb2-41b4-a869-5e01f3377585
import os, sys, json, time
from pathlib import Path
from playwright.sync_api import sync_playwright
BASE = "https://situdex.space"
D = os.path.expanduser("~/.hermes/cache/scratch/situdex-e2e-prod-20261204")
EMAIL, PW = open(f"{D}/creds.tmp").read().split()
OUT = Path.home() / "workspace/p0/evidence"; OUT.mkdir(parents=True, exist_ok=True)
PAGES = sys.argv[1].split(",") if len(sys.argv) > 1 else ["/dashboard", "/library/synthesis", "/tools/pdf", "/tools/research"]
PFX = os.environ.get("PFX", "m4")
res = []
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    for w, h in ((390, 844), (768, 1024), (1440, 900)):
        ctx = b.new_context(viewport={"width": w, "height": h}); pg = ctx.new_page(); pg.set_default_timeout(25000)
        errs = []
        pg.on("console", lambda m: errs.append(m.text[:160]) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append("PAGEERR " + str(e)[:160]))
        pg.goto(BASE + "/login", wait_until="networkidle", timeout=45000)
        pg.locator("input[type=email], input[type=text]").first.fill(EMAIL)
        pg.locator("input[type=password]").first.fill(PW)
        pg.get_by_role("button", name="Sign in").click()
        pg.wait_for_load_state("networkidle", timeout=45000); time.sleep(2)
        for path in PAGES:
            pg.goto(BASE + path, wait_until="networkidle", timeout=45000); time.sleep(2)
            name = path.strip("/").replace("/", "-") or "root"
            pg.screenshot(path=str(OUT / f"{PFX}-{name}-{w}.png"))
            sw = pg.evaluate("document.documentElement.scrollWidth"); 
            small = pg.evaluate("""()=>[...document.querySelectorAll('a,button,input,select,textarea,[role=button]')].filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0&&(r.height<44||r.width<44)&&getComputedStyle(e).visibility!='hidden'}).length""")
            res.append(dict(w=w, path=path, url=pg.url.replace(BASE, ""), hscroll=sw > w, sw=sw, small_targets=small, errs=len(errs)))
        res.append(dict(w=w, console_errors=errs[:5]))
        ctx.close()
    b.close()
for r in res: print(json.dumps(r))
