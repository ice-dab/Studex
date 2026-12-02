#!/usr/local/bin/python3
"""Debug: footer SVG shape on / (3111)."""
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 900})
    pg.goto("http://localhost:3111/", wait_until="load")
    pg.wait_for_timeout(3000)
    d = pg.evaluate("""() => {
        const f = document.querySelector('footer');
        const svgs = f ? f.querySelectorAll('svg') : [];
        return {
            footer: !!f,
            svgCount: svgs.length,
            firstSvg: svgs[0] ? svgs[0].outerHTML.slice(0, 300) : null,
            rectCount: svgs[0] ? svgs[0].querySelectorAll('rect').length : 0,
        };
    }""")
    print(d)
    b.close()
