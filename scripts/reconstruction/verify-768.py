# Verify fatality of 768px issues: hamburger toggle visibility, nav overlap, pricing layout
# Reference site vs local. Runs against local on port 3111 only.
from playwright.sync_api import sync_playwright

LOCAL = "http://localhost:3111/landing"

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 768, "height": 1024})
    pg.goto(LOCAL, wait_until="networkidle")
    pg.wait_for_timeout(1500)

    def box(sel):
        el = pg.query_selector(sel)
        if not el:
            return None
        bb = el.bounding_box()
        return (round(bb["x"]), round(bb["y"]), round(bb["width"]), round(bb["height"])) if bb else None

    print("nav desktop (md:flex):", box("nav[aria-label='Primary']"))
    print("hamburger btn:", box("button[aria-label*='menu' i], button.md\\:hidden"))
    print("CTA Open Studex:", box("a:has-text('Open Studex')"))
    # overflow check
    overflow = pg.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
    print("horizontal overflow:", overflow)
    # pricing grid
    grid = pg.query_selector("a:has-text('Student Pro')")
    print("Pro card:", box("a:has-text('Student Pro')"))
    print("Campus card:", box("a:has-text('Campus')"))
    # does Pro card overlap X range with Campus? same y = horizontal row
    pg.screenshot(path="verify-768-pricing.png", full_page=False)
    b.close()
print("done")
