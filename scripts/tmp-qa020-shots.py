"""QA visual FIXER r3: screenshot halaman terdampak QA-020 (dashboard/tools/pdf/research/transcriber/landing) @360/768/1280.
RUN_ID=faf4408c-2f1d-4d0f-b597-8ae3dbc7929f
"""
import json, os, sys, time
from playwright.sync_api import sync_playwright

FE = os.environ.get("FE", "http://127.0.0.1:3988")
OUT = os.path.expanduser("~/Documents/project_tunedintech.com/Studex-prod/shots/r3")
os.makedirs(OUT, exist_ok=True)
PAGES = ["/", "/tools/pdf", "/tools/research", "/transcriber"]
with sync_playwright() as p:
    b = p.chromium.launch()
    for w in (360, 768, 1280):
        ctx = b.new_context(viewport={"width": w, "height": 900 if w != 1280 else 800})
        pg = ctx.new_page()
        for path in PAGES:
            pg.goto(FE + path, wait_until="networkidle")
            pg.wait_for_timeout(3600 if path == "/" else 600)
            name = path.strip("/").replace("/", "-") or "landing"
            pg.screenshot(path=f"{OUT}/{name}-{w}.png", full_page=(path == "/"))
            print("shot", f"{OUT}/{name}-{w}.png")
        ctx.close()
    b.close()
print("RUN_ID=faf4408c-2f1d-4d0f-b597-8ae3dbc7929f")
