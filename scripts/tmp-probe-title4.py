#!/usr/local/bin/python3
"""Probe: dump every CSS rule whose selector matches the title <p>, incl media/specificity order, from all sheets with correct rule order."""
from playwright.sync_api import sync_playwright

JS = """() => {
    const p = document.querySelector('[data-hero-card] p');
    const hits = [];
    const walk = (rules, media) => {
        for (const r of rules) {
            if (r.cssRules) { walk(r.cssRules, r.media ? r.media.mediaText : media); continue; }
            let sel = null;
            try { sel = r.selectorText; } catch (e) {}
            if (sel) {
                for (const s of sel.split(',')) {
                    try {
                        if (p.matches(s.trim())) hits.push({media, sel: s.trim(), css: r.style?.cssText?.slice(0, 140), href: null, idx: hits.length});
                    } catch (e) {}
                }
            }
        }
    };
    for (const sheet of document.styleSheets) {
        let href = sheet.href || 'inline';
        try { walk(sheet.cssRules, null); } catch (e) { /* CORS */ }
    }
    // tag last-matched specificity manually
    return hits.map(h => ({...h, color: (h.css.match(/color: [^;]+/) || [null])[0]}));
}"""

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 900})
    pg.goto("http://localhost:3111/", wait_until="load")
    pg.locator("[data-hero-panel]").wait_for(state="visible", timeout=20000)
    pg.wait_for_timeout(1000)
    for h in pg.evaluate(JS):
        print(h)
    b.close()
