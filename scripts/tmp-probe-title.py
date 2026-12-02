#!/usr/local/bin/python3
"""Probe: why do hero paper titles compute to #FAFAF8? trace cascade."""
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 900})
    pg.goto("http://localhost:3111/", wait_until="load")
    pg.locator("[data-hero-panel]").wait_for(state="visible", timeout=20000)
    pg.wait_for_timeout(4500)  # finished state
    d = pg.evaluate("""() => {
        const p = document.querySelector('[data-hero-card] p');
        const cs = getComputedStyle(p);
        // check CSS rules matching this element for color
        let rules = [];
        for (const sheet of document.styleSheets) {
            try {
                for (const r of sheet.cssRules) {
                    try {
                        if (p.matches(r.selectorText)) rules.push(r.cssText.slice(0, 120));
                    } catch (e) {}
                }
            } catch (e) {}
        }
        return {color: cs.color, className: p.className, rules: rules.slice(0, 12)};
    }""")
    print("computed:", d["color"])
    print("class:", d["className"])
    for r in d["rules"]:
        print(" rule:", r)
    b.close()
