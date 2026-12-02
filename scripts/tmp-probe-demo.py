#!/usr/local/bin/python3
"""Verify demo section badge scores on the rendered page (3111)."""
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 900})
    pg.goto("http://localhost:3111/", wait_until="load")
    pg.locator("[data-hero-panel]").wait_for(state="visible", timeout=20000)
    # scroll to demo and wait for reveal
    pg.evaluate("document.getElementById('demo').scrollIntoView()")
    pg.wait_for_timeout(1200)
    d = pg.evaluate("""() => {
        const rows = document.querySelectorAll('#demo button[type=\"button\"]');
        return Array.from(rows).map(r => {
            const title = r.querySelector('h3')?.textContent.slice(0, 40);
            const badge = r.querySelector('span span, span')?.textContent;
            const last = r.textContent.match(/(Credible|Check|Retracted|Predatory)\\s*·?\\s*(\\d+)/);
            return {title, badge: last ? last[0] : null};
        });
    }""")
    for r in d:
        print(r)
    b.close()
