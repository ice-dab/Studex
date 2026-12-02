#!/usr/local/bin/python3
"""Probe: sections render after real scrolling (reveal triggered)."""
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 900})
    pg.goto("http://localhost:3111/", wait_until="load")
    pg.locator("[data-hero-panel]").wait_for(state="visible", timeout=20000)
    pg.wait_for_timeout(800)
    # scroll through the page gradually
    h = pg.evaluate("document.body.scrollHeight")
    y = 0
    while y < h:
        pg.evaluate(f"window.scrollTo(0, {y})")
        pg.wait_for_timeout(250)
        y += 700
    pg.wait_for_timeout(800)
    d = pg.evaluate("""() => {
        const secs = ['demo','method','how','rubric','faq'].map(id => {
            const el = document.getElementById(id);
            const wrap = el.querySelector('[class*="opacity-0"]');
            return {id, stillHidden: !!wrap, len: el.textContent.trim().length};
        });
        const f = document.querySelector('footer h2');
        return {secs, footerH2: f ? f.textContent : null};
    }""")
    print(d)
    pg.screenshot(path="shots/port-qa/full-1280-scrolled.png", full_page=True)
    b.close()
