"""QA-020: locate the 5 remaining color-contrast nodes (probably DemoSection preview rows dimmed by rowStyle)."""
import json, os
from playwright.sync_api import sync_playwright
FE = "http://127.0.0.1:3988"
AXE = open(os.path.expanduser("~/Documents/project_tunedintech.com/Studex-prod/node_modules/axe-core/axe.min.js")).read()
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 800})
    pg = ctx.new_page()
    pg.goto(FE + "/", wait_until="networkidle")
    pg.wait_for_timeout(2500)  # let demo sequence finish (stage 4 = done)
    pg.evaluate(AXE)
    d = pg.evaluate("async()=>{const r=await axe.run(document,{resultTypes:['violations']});return r.violations.filter(v=>v.id==='color-contrast').map(v=>v.nodes.map(n=>n.target))}")
    print(json.dumps(d, indent=1))
    b.close()
