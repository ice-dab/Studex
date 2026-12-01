# Post-fix verification at 768px: hamburger visible, desktop nav hidden, CTA one line, pricing 3 columns
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 768, "height": 1024})
    pg.goto("http://localhost:3111/landing", wait_until="networkidle")
    pg.wait_for_timeout(2000)
    print("desktop nav visible:", pg.is_visible("nav[aria-label='Primary']"))
    print("hamburger visible:", pg.is_visible("button[aria-label='Toggle navigation menu'], button[aria-controls='l2-mobile-menu']"))
    print("overflow:", pg.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth"))
    boxes = []
    for txt in ["Student Pro", "Campus"]:
        for e in pg.query_selector_all(f"text={txt}"):
            bb = e.bounding_box()
            if bb and bb["height"] < 60:
                boxes.append((txt, round(bb["x"]), round(bb["y"])))
    print("pricing headings:", boxes)
    # header strip screenshot
    pg.evaluate("window.scrollTo(0,0)")
    pg.screenshot(path="docs/reconstruction/local-screenshots/verify-768-header.png")
    # pricing region
    pg.locator("#pricing").scroll_into_view_if_needed()
    pg.wait_for_timeout(800)
    pg.screenshot(path="docs/reconstruction/local-screenshots/verify-768-pricing.png")
    # full page mobile-menu open test
    pg.evaluate("window.scrollTo(0,0)")
    btn = pg.locator("button[aria-controls='l2-mobile-menu']")
    btn.click()
    pg.wait_for_timeout(500)
    print("menu open after click:", pg.is_visible("#l2-mobile-menu"))
    b.close()
print("done")
