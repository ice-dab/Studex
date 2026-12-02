#!/usr/local/bin/python3
# RUN_ID=53482598-2693-41a7-b7a1-e75f7054feb1
# Debug: read inline transform + wrap rect while hovering TR corner.
from playwright.sync_api import sync_playwright

BASE = "http://localhost:3111/landing"
CHROME = ("/Users/khalisalfaruq/Library/Caches/ms-playwright/chromium-1234/chrome-mac-arm64/"
          "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing")

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME)
    page = browser.new_context(viewport={"width": 1440, "height": 900}).new_page()
    page.goto(BASE, wait_until="load")
    page.locator("[data-hero-panel]").wait_for(state="visible", timeout=20000)
    box = page.locator("[data-hero-panel]").bounding_box()
    x, y, w, h = box["x"], box["y"], box["width"], box["height"]
    print("panel box:", box)
    page.mouse.move(80, 500)
    page.wait_for_timeout(500)
    for i, (mx, my) in enumerate([(x + w - 8, y + 8), (x + w / 2 + 100, y + h / 2), (x + 8, y + h - 8)]):
        page.mouse.move(mx, my)
        for wait in (200, 900):
            page.wait_for_timeout(wait)
            st = page.evaluate(
                """() => {
                const board = document.querySelector('[data-hero-panel]');
                const wrap = board.parentElement;
                const r = wrap.getBoundingClientRect();
                return {inline: board.style.transform, wrapRect: [r.x, r.y, r.width, r.height]};
            }"""
            )
            print(f"pt{i} wait{wait}: {st['inline']} wrap={st['wrapRect']}")
    browser.close()
