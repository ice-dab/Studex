"""QA-020: inspect watermark element state at load (clip-path, size)."""
import json, os
from playwright.sync_api import sync_playwright
FE = "http://127.0.0.1:3988"
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 800})
    pg = ctx.new_page()
    pg.goto(FE + "/", wait_until="networkidle")
    pg.wait_for_timeout(500)
    d = pg.evaluate("(()=>{const els=[...document.querySelectorAll('p,h2,span')];const el=els.find(e=>(e.textContent||'').trim()==='Situdex'&&getComputedStyle(e).fontSize.startsWith('2'));if(!el)return 'notfound';const r=el.getBoundingClientRect();const cs=getComputedStyle(el);return {cls:el.className.slice(0,80),clip:cs.clipPath,rect:[r.x,r.y,r.width,r.height],color:cs.color,fontSize:cs.fontSize}})()")
    print(json.dumps(d))
    b.close()
