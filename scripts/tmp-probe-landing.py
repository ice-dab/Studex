#!/usr/local/bin/python3
"""Probe: / vs /landing on 3111, capture console + errors."""
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    for path in ["/", "/landing"]:
        logs = []
        pg = b.new_page(viewport={"width": 1280, "height": 900})
        pg.on("console", lambda m: logs.append(f"{m.type}: {m.text[:200]}"))
        pg.on("pageerror", lambda e: logs.append(f"pageerror: {str(e)[:300]}"))
        pg.goto(f"http://localhost:3111{path}", wait_until="load")
        pg.wait_for_timeout(4000)
        print(f"== {path}: hero-panel={pg.locator('[data-hero-panel]').count()} stamp={pg.locator('[data-testid=hero-caught-stamp]').count()} bodylen={len(pg.inner_text('body'))}")
        for l in logs[:10]:
            print("  ", l)
        pg.close()
    b.close()
