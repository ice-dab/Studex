#!/usr/local/bin/python3
"""Probe: mobile 360 overflow — measure document scrollWidth vs viewport."""
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 360, "height": 800})
    pg.goto("http://localhost:3111/", wait_until="load")
    pg.locator("[data-hero-panel]").wait_for(state="visible", timeout=20000)
    pg.wait_for_timeout(1000)
    d = pg.evaluate("""() => {
        const doc = document.documentElement;
        const wide = [];
        document.querySelectorAll('body *').forEach(el => {
            const r = el.getBoundingClientRect();
            if (r.right > 361 && r.width < 3000) {
                wide.push({tag: el.tagName, cls: (el.className||'').toString().slice(0, 70), right: Math.round(r.right), w: Math.round(r.width)});
            }
        });
        return {scrollW: doc.scrollWidth, vw: window.innerWidth, wide: wide.slice(0, 12)};
    }""")
    print("scrollWidth:", d["scrollW"], "viewport:", d["vw"])
    for w in d["wide"]:
        print(" ", w)
    b.close()
