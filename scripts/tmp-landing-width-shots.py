# Width QA: shots 360/768/1366/1440/1920 + overflow + touch-target + measure checks
import os, json
from playwright.sync_api import sync_playwright

OUT = "/Users/khalisalfaruq/Documents/project_tunedintech.com/Studex/.lead/landing-20261201/screens"
os.makedirs(OUT, exist_ok=True)
BASE = "http://localhost:4187"

WIDTHS = [360, 768, 1366, 1440, 1920]
report = []

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page()
    for w in WIDTHS:
        pg.set_viewport_size({"width": w, "height": 1000 if w > 400 else 900})
        pg.goto(BASE, wait_until="networkidle")
        name = f"landing-{w}.png"
        pg.screenshot(path=f"{OUT}/{name}", full_page=True)

        # overflow check
        overflow = pg.evaluate(
            "() => document.documentElement.scrollWidth - document.documentElement.clientWidth"
        )
        # container actual width
        main_w = pg.evaluate(
            "() => document.querySelector('main').getBoundingClientRect().width"
        )
        # hero measure: subtitle width (max-w-[540px] caps it)
        sub_w = pg.evaluate(
            "() => { const els=[...document.querySelectorAll('main p')]; return els[1].getBoundingClientRect().width; }"
        )
        # step body text width (widest readable text in 3-col grid)
        step_w = pg.evaluate(
            "() => document.querySelector('#how-it-works p.text-sm').getBoundingClientRect().width"
        )
        # touch targets: any button/a < 44px in height?
        small_targets = pg.evaluate(
            """() => [...document.querySelectorAll('a, button')]
                 .filter(e => e.offsetParent !== null)
                 .filter(e => { const r = e.getBoundingClientRect(); return r.height < 44 || r.width < 44; })
                 .length"""
        )
        row = {
            "w": w, "overflow_px": overflow, "main_width": round(main_w),
            "hero_sub_w": round(sub_w), "step_text_w": round(step_w),
            "targets_under_44": small_targets,
        }
        report.append(row)
        print("saved", name, row)
    b.close()

with open(f"{OUT}/width-report.json", "w") as f:
    json.dump(report, f, indent=2)
print("DONE")
