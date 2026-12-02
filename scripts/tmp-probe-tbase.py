#!/usr/local/bin/python3
"""Probe: which elements lose color to .sm:text-base color variant."""
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 900})
    pg.goto("http://localhost:3111/", wait_until="load")
    pg.locator("[data-hero-panel]").wait_for(state="visible", timeout=20000)
    pg.wait_for_timeout(1000)
    d = pg.evaluate("""() => {
        const els = document.querySelectorAll('.text-base');
        return Array.from(els).slice(0, 8).map(e => {
            const cs = getComputedStyle(e);
            return {cls: e.className.slice(0, 80), color: cs.color, text: e.textContent.slice(0, 30)};
        });
    }""")
    for r in d:
        print(r)
    b.close()
