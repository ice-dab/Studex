# Get bounding boxes of pricing cards at 768px to verify vertical stacking vs 3-col grid
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 768, "height": 1024})
    pg.goto("http://localhost:3111/landing", wait_until="networkidle")
    pg.wait_for_timeout(1500)
    for txt in ["Student Pro", "Campus", "Priced for a student budget"]:
        els = pg.query_selector_all(f"text={txt}")
        for e in els:
            bb = e.bounding_box()
            if bb:
                print(txt, (round(bb["x"]), round(bb["y"]), round(bb["width"]), round(bb["height"])))
    b.close()
print("done")
