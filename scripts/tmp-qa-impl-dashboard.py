#!/usr/bin/env python3
# QA probe of /dashboard2 implementation: screenshots 1440/768/390, interactions, a11y contrast + overflow checks.
# Note: root layout wraps children in max-w-6xl <main>; dashboard2 negates it via .v2-shell.
import time, json
from playwright.sync_api import sync_playwright

URL = "http://localhost:3111/dashboard2"
OUT = "docs/reconstruction/dashboard"

with sync_playwright() as p:
    browser = p.chromium.launch()
    pg = browser.new_page(viewport={"width": 1440, "height": 900})
    errs = []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.goto(URL, wait_until="domcontentloaded")
    for _ in range(30):
        if pg.locator("button").count() > 10:
            break
        time.sleep(1)
    time.sleep(2)
    pg.screenshot(path=f"{OUT}/impl-full-1440.png", full_page=True)

    # nav clicks (scope to the visible <aside> so the hidden MobileDrawer copy is not matched)
    for name in ["Papers", "History", "Rubric", "Settings", "Search"]:
        pg.locator(f"aside nav button:has-text('{name}')").first.click(force=True)
        time.sleep(0.5)
    pg.screenshot(path=f"{OUT}/impl-nav-back-search.png", full_page=True)

    # filter chips
    pg.locator("[role=group] button:has-text('Credible')").first.click(); time.sleep(0.5)
    pg.screenshot(path=f"{OUT}/impl-filter-credible.png", full_page=True)
    pg.locator("[role=group] button:has-text('Flagged')").first.click(); time.sleep(0.5)
    pg.screenshot(path=f"{OUT}/impl-filter-flagged.png", full_page=True)
    pg.locator("[role=group] button:has-text('All')").first.click(); time.sleep(0.4)

    # card select
    pg.locator("button", has_text="The Attention Economy").first.click(); time.sleep(0.6)
    pg.screenshot(path=f"{OUT}/impl-detail-card0.png", full_page=True)

    # hide filters
    pg.locator("button:has-text('Hide filters')").first.click(); time.sleep(0.5)
    pg.screenshot(path=f"{OUT}/impl-hidefilters.png", full_page=True)
    pg.locator("button:has-text('Show filters')").first.click(); time.sleep(0.4)

    # lang toggle
    pg.locator("button[aria-label='Toggle language English / Bahasa Melayu']").first.click(); time.sleep(0.4)
    pg.screenshot(path=f"{OUT}/impl-lang-bm.png", full_page=True)
    pg.locator("button[aria-label='Toggle language English / Bahasa Melayu']").first.click(); time.sleep(0.3)

    # hover card
    pg.locator("button", has_text="Generative Models").first.hover(); time.sleep(0.4)
    pg.screenshot(path=f"{OUT}/impl-hover-card.png")
    bg = pg.evaluate("getComputedStyle(document.querySelector('button', )).backgroundColor")

    # responsive
    for w, h, tag in [(768, 1024, "768"), (390, 844, "390")]:
        pg.set_viewport_size({"width": w, "height": h})
        time.sleep(0.8)
        pg.screenshot(path=f"{OUT}/impl-full-{tag}.png", full_page=True)
        # mobile drawer
        if w < 1024:
            pg.locator("button[aria-label='Open workspace menu']").first.click()
            time.sleep(0.6)
            pg.screenshot(path=f"{OUT}/impl-drawer-{tag}.png")
            pg.locator("button[aria-label='Close menu']").first.click()
            time.sleep(0.4)
        # overflow check
        ov = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        print(f"overflow@{tag}:", ov)

    pg.set_viewport_size({"width": 1440, "height": 900})

    # contrast audit of key pairs
    audit = pg.evaluate("""() => {
      const pairs = [
        ['#1A1A18', '#F8F7F2', 'ink on bg'],
        ['#6E6E68', '#F8F7F2', 'muted on bg'],
        ['#5E5D58', '#F8F7F2', 'ticker text'],
        ['#0A6847', '#F8F7F2', 'emerald on bg'],
        ['#B9382C', '#F8EAE8', 'red on alert bg'],
        ['#0A6847', '#E3EFEA', 'emerald on green pill'],
        ['#5C3B38', '#F8EAE8', 'alert body'],
      ];
      function lum(hex) {
        const c = hex.replace('#','').match(/.{2}/g).map(x => parseInt(x,16)/255);
        const f = v => v <= 0.03928 ? v/12.92 : Math.pow((v+0.055)/1.055, 2.4);
        return 0.2126*f(c[0]) + 0.7152*f(c[1]) + 0.0722*f(c[2]);
      }
      return pairs.map(([fg,bg,label]) => {
        const l1 = lum(fg), l2 = lum(bg);
        const r = (Math.max(l1,l2)+0.05)/(Math.min(l1,l2)+0.05);
        return `${label}: ${r.toFixed(2)} ${r >= 4.5 ? 'PASS' : 'FAIL'}`;
      }).join('\\n');
    }""")
    print("CONTRAST:\n" + audit)

    # reduced motion check
    pg.emulate_media(reduced_motion="reduce")
    time.sleep(0.3)
    anim = pg.evaluate("getComputedStyle(document.querySelector('.animate-v2-marquee')).animationName")
    print("marquee anim under reduced-motion (css rule expected none via global):", anim)
    pg.emulate_media(reduced_motion="no-preference")

    print("console errors:", errs[:5] if errs else "none")
    browser.close()
print("QA DONE")
