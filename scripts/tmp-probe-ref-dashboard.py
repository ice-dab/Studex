#!/usr/bin/env python3
# Exhaustive probe of reference dashboard: screenshots, views, hovers, filters, toggles.
import json, time, sys
from playwright.sync_api import sync_playwright

BASE = "https://studex-papers--84f0uvc6.preview.emergentagent.com/"
OUT = "docs/reconstruction/dashboard"

with sync_playwright() as p:
    browser = p.chromium.launch()
    pg = browser.new_page(viewport={"width": 1440, "height": 900})
    pg.goto(BASE, wait_until="domcontentloaded")
    # wait app render
    for _ in range(30):
        if pg.locator(".nav-item").count() >= 5:
            break
        time.sleep(1)
    time.sleep(2)
    # click Resume if present
    try:
        pg.get_by_text("Resume", exact=False).first.click(timeout=3000)
        time.sleep(2)
    except Exception as e:
        print("resume click fail:", e)
    time.sleep(3)
    pg.screenshot(path=f"{OUT}/ref-full-1440.png")

    # hover nav items
    for name in ["Search", "Papers", "History", "Rubric", "Settings"]:
        item = pg.locator(f".nav-item:has-text('{name}')").first
        item.hover()
        time.sleep(0.4)
        pg.screenshot(path=f"{OUT}/ref-hover-nav-{name.lower()}.png")

    # click each nav + screenshot view
    for name in ["Papers", "History", "Rubric", "Settings", "Search"]:
        pg.locator(f".nav-item:has-text('{name}')").first.click()
        time.sleep(1.2)
        pg.screenshot(path=f"{OUT}/ref-view-{name.lower()}.png")

    # gather visible text of each view
    views = {}
    for name in ["Papers", "History", "Rubric", "Settings", "Search"]:
        pg.locator(f".nav-item:has-text('{name}')").first.click()
        time.sleep(0.8)
        views[name] = pg.evaluate("document.body.innerText")
    with open(f"{OUT}/ref-views-text.json", "w") as f:
        json.dump(views, f, indent=1)

    # back to Search (default)
    pg.locator(".nav-item:has-text('Search')").first.click()
    time.sleep(0.8)

    # hover paper cards (idle shot first already have)
    for i in range(4):
        card = pg.locator(".paper-card").nth(i)
        card.hover()
        time.sleep(0.4)
        pg.screenshot(path=f"{OUT}/ref-hover-card-{i}.png")

    # hover filter chips
    for label in ["Credible", "Check", "Flagged"]:
        pg.locator(f"button:has-text('{label}')").first.hover()
        time.sleep(0.4)
        pg.screenshot(path=f"{OUT}/ref-hover-chip-{label.lower()}.png")

    # click chips
    for label in ["Credible", "Flagged", "All"]:
        pg.locator(f"button:has-text('{label}')").first.click()
        time.sleep(0.8)
        pg.screenshot(path=f"{OUT}/ref-filter-{label.lower()}.png")

    # click another card -> detail panel change
    pg.locator(".paper-card").nth(0).click()
    time.sleep(0.8)
    pg.screenshot(path=f"{OUT}/ref-detail-card0.png")
    det0 = pg.evaluate("document.body.innerText")

    # hide filters
    pg.locator("button:has-text('Hide filters')").first.click()
    time.sleep(0.8)
    pg.screenshot(path=f"{OUT}/ref-hidefilters.png")
    hf = pg.evaluate("document.body.innerText")

    # lang toggle
    pg.locator(".lang-toggle").first.click()
    time.sleep(0.8)
    pg.screenshot(path=f"{OUT}/ref-lang-bm.png")
    bm = pg.evaluate("document.body.innerText")
    pg.locator(".lang-toggle").first.click()
    time.sleep(0.5)

    # hover buttons (export, hide filters)
    for label in ["Export .md", "Export .pdf", "Hide filters"]:
        try:
            pg.locator(f"button:has-text('{label}')").first.hover()
            time.sleep(0.4)
            pg.screenshot(path=f"{OUT}/ref-hover-btn-{label.replace(' ','').replace('.','')}.png")
        except Exception as e:
            print("hover fail", label, e)

    # hover global search + avatar region
    pg.locator("input").first.hover()
    time.sleep(0.4)
    pg.screenshot(path=f"{OUT}/ref-hover-gsearch.png")

    # computed styles dump for key elements
    styles = pg.evaluate("""() => {
      const pick = (sel) => {
        const el = document.querySelector(sel);
        if (!el) return null;
        const s = getComputedStyle(el);
        return {bg: s.backgroundColor, color: s.color, border: s.borderColor, font: s.fontFamily + ' ' + s.fontSize, radius: s.borderRadius, transform: s.transform, shadow: s.boxShadow, padding: s.padding, cursor: s.cursor};
      };
      return {
        sidebar: pick('.sidebar, aside'),
        navItem: pick('.nav-item'),
        navItemActive: pick('.nav-item.active'),
        ticker: pick('[class*=ticker], [class*=marquee]'),
        paperCard: pick('.paper-card'),
        paperCardSelected: pick('.paper-card.selected'),
        chipActive: pick('button.active'),
        searchInput: pick('.search-input, input[type=text], input:not([type])'),
        exportMd: null,
        detailPanel: pick('.detail, [class*=detail]')
      };
    }""")
    with open(f"{OUT}/ref-styles.json", "w") as f:
        json.dump(styles, f, indent=1)

    # 768 and 390
    for w, h, tag in [(768, 1024, "768"), (390, 844, "390")]:
        pg.set_viewport_size({"width": w, "height": h})
        time.sleep(1)
        pg.screenshot(path=f"{OUT}/ref-full-{tag}.png", full_page=True)

    # user card click
    pg.set_viewport_size({"width": 1440, "height": 900})
    try:
        pg.locator("text=Alex Morgan").first.click()
        time.sleep(0.8)
        pg.screenshot(path=f"{OUT}/ref-usercard-click.png")
        uc = pg.evaluate("document.body.innerText")
        with open(f"{OUT}/ref-usercard-text.txt", "w") as f:
            f.write(uc)
    except Exception as e:
        print("usercard fail", e)

    browser.close()
print("PROBE DONE")
