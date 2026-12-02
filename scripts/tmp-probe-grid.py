#!/usr/local/bin/python3
"""Probe: who gives the hero left column 539px on 360px? walk grid."""
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 360, "height": 800})
    pg.goto("http://localhost:3111/", wait_until="load")
    pg.locator("[data-hero-panel]").wait_for(state="visible", timeout=20000)
    pg.wait_for_timeout(800)
    d = pg.evaluate("""() => {
        const col = document.querySelector('#top .grid > div.min-w-0, #top .grid > div');
        const grid = col.parentElement;
        const gcs = getComputedStyle(grid);
        const ccs = getComputedStyle(col);
        return {
            gridCls: grid.className.slice(0, 80),
            gridTemplate: gcs.gridTemplateColumns, gridW: grid.getBoundingClientRect().width,
            colW: col.getBoundingClientRect().width, colMinW: ccs.minWidth, colJustify: ccs.justifySelf,
            gridJustify: gcs.justifyItems, gridAuto: gcs.gridAutoColumns,
            l2: getComputedStyle(document.querySelector('.l2-shell')).width,
        };
    }""")
    print(d)
    b.close()
