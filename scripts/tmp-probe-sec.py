#!/usr/local/bin/python3
"""Probe: scroll + reveal sections on full page; also paper titles visibility."""
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 900})
    pg.goto("http://localhost:3111/", wait_until="load")
    pg.locator("[data-hero-panel]").wait_for(state="visible", timeout=20000)
    pg.wait_for_timeout(500)

    # full-page screenshot while sections are still unrevealed (opacity 0)?
    vis = pg.evaluate("""() => {
        const secs = ['demo','method','how','rubric','faq'].map(id => {
            const el = document.getElementById(id);
            if (!el) return {id, missing: true};
            const wrap = el.querySelector('.opacity-0, [class*="opacity-0"]');
            const r = el.getBoundingClientRect();
            return {id, top: Math.round(r.top + scrollY), hidden: !!wrap, len: el.textContent.length};
        });
        const titles = Array.from(document.querySelectorAll('[data-hero-card] p')).map(p => {
            const cs = getComputedStyle(p);
            return {text: p.textContent.slice(0, 40), color: cs.color, bg: getComputedStyle(p.closest('li')).backgroundColor};
        });
        return {secs, titles};
    }""")
    print("sections:", vis["secs"])
    print("titles:", vis["titles"])
    b.close()
