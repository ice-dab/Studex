#!/usr/bin/env python3
# Diff idle vs hover screenshots region-wise to detect hover effects + probe hover CSS.
import time, json
from playwright.sync_api import sync_playwright
from PIL import Image, ImageChops

BASE = "https://studex-papers--84f0uvc6.preview.emergentagent.com/"
OUT = "docs/reconstruction/dashboard"

# CSS-state probe: hover element, read its own computed style vs non-hover.
with sync_playwright() as p:
    browser = p.chromium.launch()
    pg = browser.new_page(viewport={"width": 1440, "height": 900})
    pg.goto(BASE, wait_until="domcontentloaded")
    for _ in range(30):
        if pg.locator(".nav-item").count() >= 5:
            break
        time.sleep(1)
    time.sleep(3)

    def style_of(sel):
        return pg.evaluate("""(sel) => {
          const el = document.querySelector(sel);
          if (!el) return null;
          const s = getComputedStyle(el);
          return {bg:s.backgroundColor, color:s.color, bc:s.borderColor, tr:s.transform, sh:s.boxShadow, cur:s.cursor};
        }""", sel)

    report = {}
    probes = [
        ("navIdle", ".nav-item:not(.active)"),
        ("cardIdle", ".paper-card:not(.selected)"),
        ("chipIdle", ".filter-chip, button:not(.active)"),
    ]
    # hover nav
    pg.locator(".nav-item").nth(1).hover(); time.sleep(0.5)
    report["navHover"] = style_of(".nav-item:not(.active)")
    # hover card 1 (CE)
    pg.locator(".paper-card").nth(1).hover(); time.sleep(0.5)
    report["cardHover"] = style_of(".paper-card:not(.selected)")
    # hover chip
    try:
        pg.locator("button", has_text="Credible").first.hover(); time.sleep(0.5)
        report["chipHover"] = style_of("button:not(.active)")
    except Exception as e:
        report["chipHover"] = str(e)
    # hover export buttons
    try:
        pg.locator("button", has_text="Export .md").first.hover(); time.sleep(0.5)
        report["exportMdHover"] = style_of("button")
        pg.locator("button", has_text="Export .pdf").first.hover(); time.sleep(0.5)
        report["exportPdfHover"] = style_of("button")
    except Exception as e:
        report["exportHover"] = str(e)
    # full doc html for hover/transition css rules
    css = pg.evaluate("""() => Array.from(document.styleSheets).flatMap(sh => {
      try { return Array.from(sh.cssRules).map(r => r.cssText); } catch(e) { return []; }
    }).filter(t => /:hover|:active|transition|@keyframes|animation/.test(t))""")
    with open(f"{OUT}/ref-hover-css-rules.json", "w") as f:
        json.dump({"states": report, "css": css}, f, indent=1)
    browser.close()

# pixel diff hover-card-1 vs idle full to bound changed region
a = Image.open(f"{OUT}/ref-full-1440.png").convert("RGB")
b = Image.open(f"{OUT}/ref-hover-card-1.png").convert("RGB")
diff = ImageChops.difference(a, b)
bbox = diff.getbbox()
print("card1 hover diff bbox:", bbox)
a2 = Image.open(f"{OUT}/ref-full-1440.png").convert("RGB")
b2 = Image.open(f"{OUT}/ref-hover-nav-papers.png").convert("RGB")
print("nav hover diff bbox:", ImageChops.difference(a2, b2).getbbox())
print("DONE")
