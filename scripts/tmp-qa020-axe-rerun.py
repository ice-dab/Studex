"""QA-020 FIXER r3: axe rerun lokal (FE :3988, unauth + signup flow). 3 viewports.
Muat ulang tools/f_ui_audit.py dengan FE baru; bukti: 0 critical/serious.
RUN_ID=faf4408c-2f1d-4d0f-b597-8ae3dbc7929f
"""
import json, os, re, sys, time
from playwright.sync_api import sync_playwright

FE = os.environ.get("FE", "http://127.0.0.1:3988")
AXE = open(os.path.expanduser("~/Documents/project_tunedintech.com/Studex-prod/node_modules/axe-core/axe.min.js")).read()
PAGES = sys.argv[1:] or ["/dashboard", "/workspace", "/tools/pdf", "/tools/research", "/transcriber", "/"]

res = []
with sync_playwright() as p:
    b = p.chromium.launch()
    for vp, size in [("desktop", {"width": 1280, "height": 800}), ("tablet", {"width": 768, "height": 1024}), ("mobile", {"width": 375, "height": 812})]:
        ctx = b.new_context(viewport=size)
        pg = ctx.new_page()
        # signup synthetic user agar halaman authenticated render penuh
        pg.goto(FE + "/signup", wait_until="networkidle")
        pg.fill("input[type=text]", "QA Final R3")
        pg.fill("input[type=email]", f"qa-r3-{vp}-{int(time.time())}@example.test")
        for i in range(pg.locator("input[type=password]").count()):
            pg.locator("input[type=password]").nth(i).fill("Sup3rSecret!pass")
        cb = pg.locator("input[type=checkbox]")
        for i in range(cb.count()):
            try: cb.nth(i).check()
            except Exception: pass
        try:
            pg.locator("button[type=submit]").first.click(timeout=5000)
            pg.wait_for_timeout(2500)
        except Exception as e:
            print("signup note:", str(e)[:100])
        for path in PAGES:
            pg.goto(FE + path, wait_until="networkidle")
            # QA-020: hero demo sequence (4 stages, ~3s) sengaja dim rows mid-animation
            # (opacity .35) — tunggu state stabil agar audit mengukur resting state.
            pg.wait_for_timeout(3600 if path == "/" else 600)
            pg.evaluate(AXE)
            a = pg.evaluate("async()=>{const r=await axe.run(document,{resultTypes:['violations']});return r.violations.map(v=>({id:v.id,impact:v.impact,n:v.nodes.length}))}")
            res.append(dict(vp=vp, path=path, axe=a))
        ctx.close()
    b.close()

agg = {}
for r in res:
    for v in r["axe"]:
        if v["impact"] in ("serious", "critical"):
            agg[(v["id"], v["impact"])] = agg.get((v["id"], v["impact"]), 0) + v["n"]
json.dump(res, open("/tmp/axe-r3.json", "w"), indent=1)
print("RUN_ID=faf4408c-2f1d-4d0f-b597-8ae3dbc7929f")
print("serious/critical:", agg or "NONE")
allv = {}
for r in res:
    for v in r["axe"]:
        allv[v["id"]] = allv.get(v["id"], 0) + v["n"]
print("all violations (incl moderate/minor):", allv)
