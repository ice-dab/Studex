# Screenshot landing at 360/768/1280 + verify filter pills + routes 200
import os, sys, re
from playwright.sync_api import sync_playwright

OUT = "/Users/khalisalfaruq/Documents/project_tunedintech.com/Studex/.lead/landing-20261201/screens"
os.makedirs(OUT, exist_ok=True)
BASE = "http://localhost:4187"

def shot(page, w, name):
    page.set_viewport_size({"width": w, "height": 1000 if w > 400 else 900})
    page.goto(BASE, wait_until="networkidle")
    page.screenshot(path=f"{OUT}/{name}", full_page=True)
    print("saved", name)

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page()
    shot(pg, 360, "landing-360.png")
    shot(pg, 768, "landing-768.png")
    shot(pg, 1280, "landing-1280.png")

    # filter pill functional check on 1280
    pg.set_viewport_size({"width": 1280, "height": 900})
    pg.goto(BASE, wait_until="networkidle")
    pills = pg.locator("button[aria-pressed]")
    print("pill count:", pills.count())
    for label in ["Credible", "Check venue", "Flagged", "All"]:
        pg.get_by_role("button", name=re.compile(rf"^{re.escape(label)}\b")).click()
        rows = pg.locator("main ul > li").count()
        print("filter", label, "-> rows:", rows)
    # toggle BM
    pg.get_by_role("button", name="BM", exact=True).click()
    h1 = pg.locator("h1").inner_text()
    print("BM h1:", h1)
    pg.screenshot(path=f"{OUT}/landing-1280-bm.png", full_page=True)
    pg.get_by_role("button", name="EN", exact=True).click()

    # route status checks
    for path in ["/", "/login", "/signup"]:
        r = pg.request.get(BASE + path)
        print("route", path, r.status)
    b.close()
print("DONE")
