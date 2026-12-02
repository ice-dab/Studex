#!/usr/local/bin/python3
"""Probe: title color before/after demo; inline style overrides?"""
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 900})
    pg.goto("http://localhost:3111/", wait_until="load")
    pg.locator("[data-hero-panel]").wait_for(state="visible", timeout=20000)
    for label, wait in [("frame0", 200), ("600ms", 600), ("1200ms", 400), ("final", 3500)]:
        pg.wait_for_timeout(wait)
        d = pg.evaluate("""() => {
            const p = document.querySelector('[data-hero-card] p');
            return {color: getComputedStyle(p).color, inline: p.getAttribute('style'),
                    parentLi: p.closest('li').getAttribute('style')};
        }""")
        print(label, d)
    b.close()
