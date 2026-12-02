#!/usr/local/bin/python3
"""Full-page visual QA screenshots at 1280/768/360 + stage sequence."""
from playwright.sync_api import sync_playwright

BASE = "http://localhost:3111/"
OUT = "shots/port-qa"

with sync_playwright() as p:
    b = p.chromium.launch()
    for w, h in [(1280, 900), (768, 900), (360, 800)]:
        ctx = b.new_context(viewport={"width": w, "height": h})
        pg = ctx.new_page()
        pg.goto(BASE, wait_until="load")
        pg.locator("[data-hero-panel]").wait_for(state="visible", timeout=20000)
        # verifying frame
        pg.wait_for_timeout(1000)
        pg.screenshot(path=f"{OUT}/full-{w}-verifying.png")
        # final frame
        pg.wait_for_timeout(3500)
        pg.screenshot(path=f"{OUT}/full-{w}-final.png")
        # full page (finished state)
        pg.screenshot(path=f"{OUT}/full-{w}-page.png", full_page=True)
        ctx.close()
    b.close()
print("done")
