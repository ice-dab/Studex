#!/usr/local/bin/python3
"""Probe: walk up ancestors, first one that sets color to FAFAF8."""
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 900})
    pg.goto("http://localhost:3111/", wait_until="load")
    pg.locator("[data-hero-panel]").wait_for(state="visible", timeout=20000)
    pg.wait_for_timeout(1000)
    d = pg.evaluate("""() => {
        const out = [];
        let el = document.querySelector('[data-hero-card] p');
        while (el && el !== document.documentElement) {
            const cs = getComputedStyle(el);
            out.push({tag: el.tagName, cls: (el.className || '').toString().slice(0, 60), color: cs.color, style: el.getAttribute('style')});
            el = el.parentElement;
        }
        return out;
    }""")
    for row in d:
        print(row)
    b.close()
