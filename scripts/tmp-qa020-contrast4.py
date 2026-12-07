"""QA-020: detail — where do the OTHER 4 contrast nodes come from? axe with scroll stopped at hero."""
import json, os
from playwright.sync_api import sync_playwright
FE = "http://127.0.0.1:3988"
AXE = open(os.path.expanduser("~/Documents/project_tunedintech.com/Studex-prod/node_modules/axe-core/axe.min.js")).read()
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 800})
    pg = ctx.new_page()
    pg.goto(FE + "/", wait_until="networkidle")
    pg.wait_for_timeout(500)  # no scroll: hero demo mid-run
    pg.evaluate(AXE)
    d = pg.evaluate("async()=>{const r=await axe.run(document,{resultTypes:['violations']});return r.violations.filter(v=>v.id==='color-contrast').map(v=>v.nodes.map(n=>[n.target[0],n.failureSummary.split(String.fromCharCode(10))[1].slice(0,160)]))}")
    print("noscrol:", json.dumps(d))
    pg.wait_for_timeout(2500)  # demo done
    d2 = pg.evaluate("async()=>{const r=await axe.run(document,{resultTypes:['violations']});return r.violations.filter(v=>v.id==='color-contrast').map(v=>v.nodes.map(n=>[n.target[0],n.failureSummary.split(String.fromCharCode(10))[1].slice(0,160)]))}")
    print("donewait:", json.dumps(d2))
    b.close()
