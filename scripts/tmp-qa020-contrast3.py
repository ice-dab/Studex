"""QA-020: scroll to footer, wait, rerun axe color-contrast on /."""
import json, os
from playwright.sync_api import sync_playwright
FE = "http://127.0.0.1:3988"
AXE = open(os.path.expanduser("~/Documents/project_tunedintech.com/Studex-prod/node_modules/axe-core/axe.min.js")).read()
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 800})
    pg = ctx.new_page()
    pg.goto(FE + "/", wait_until="networkidle")
    pg.wait_for_timeout(600)
    pg.mouse.wheel(0, 20000)
    pg.wait_for_timeout(1200)
    pg.mouse.wheel(0, 20000)
    pg.wait_for_timeout(800)
    pg.evaluate(AXE)
    d = pg.evaluate("async()=>{const r=await axe.run(document,{resultTypes:['violations']});return r.violations.filter(v=>v.id==='color-contrast').map(v=>v.nodes.map(n=>[n.target[0],n.failureSummary.split(String.fromCharCode(10))[1].slice(0,150)]))}")
    print(json.dumps(d, indent=1))
    b.close()
