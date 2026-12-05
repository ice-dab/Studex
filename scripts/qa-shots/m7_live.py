#!/usr/bin/env python3
# M7 live: login situdex.space, buka halaman proyek 390/768/1440, uji interaksi, screenshot, cek gerbang.
# RUN_ID=0f727129-fcb2-41b4-a869-5e01f3377585
import os, sys, json, time
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = "https://situdex.space"
API = "https://api.situdex.space"
D = os.path.expanduser("~/.hermes/cache/scratch/situdex-e2e-prod-20261204")
EMAIL, PW = open(f"{D}/creds.tmp").read().split()
OUT = Path.home() / "workspace/p0/evidence"; OUT.mkdir(parents=True, exist_ok=True)
PFX = os.environ.get("PFX", "m7")
res = []

SMALL = """()=>[...document.querySelectorAll('a,button,input:not([type=file]),select,textarea,[role=button],[role=tab],[role=option],[role=menuitem]')].filter(e=>{const r=e.getBoundingClientRect();const cs=getComputedStyle(e);return r.width>0&&r.height>0&&cs.visibility!='hidden'&&!e.closest('[aria-hidden=true]')&&(r.height<44||r.width<44)}).map(e=>(e.tagName+':'+(e.getAttribute('aria-label')||e.textContent||'').trim().slice(0,30)+':'+Math.round(e.getBoundingClientRect().width)+'x'+Math.round(e.getBoundingClientRect().height)))"""
SMALLTXT = """()=>{const bad=[];const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;while(n=w.nextNode()){const t=n.textContent.trim();if(!t)continue;const e=n.parentElement;if(!e||e.closest('[aria-hidden=true],script,style,.sr-only'))continue;const r=e.getBoundingClientRect();if(!r.width||!r.height)continue;const fs=parseFloat(getComputedStyle(e).fontSize);if(fs<14)bad.push(t.slice(0,25)+':'+fs)}return bad.slice(0,8)}"""

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    for w, h in ((390, 844), (768, 1024), (1440, 900)):
        ctx = b.new_context(viewport={"width": w, "height": h}); pg = ctx.new_page(); pg.set_default_timeout(25000)
        errs = []
        pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append("PAGEERR " + str(e)[:200]))
        pg.goto(BASE + "/login", wait_until="networkidle", timeout=45000)
        pg.locator("input[type=email], input[type=text]").first.fill(EMAIL)
        pg.locator("input[type=password]").first.fill(PW)
        pg.get_by_role("button", name="Sign in").click()
        pg.wait_for_load_state("networkidle", timeout=45000); time.sleep(2)
        # cari workspace+proyek via API (token localStorage)
        info = pg.evaluate("""async (API)=>{const t=localStorage.getItem('studex-token');const H={Authorization:'Bearer '+t,'Content-Type':'application/json'};
          const ws=(await (await fetch(API+'/api/workspaces',{headers:H})).json()).workspaces;
          for(const w of ws){const ps=(await (await fetch(API+'/api/workspaces/'+w.id+'/projects',{headers:H})).json()).projects; if(ps.length) return {wid:w.id,pid:ps[0].id,n:ps.length}}
          const w=ws[0]; const r=await (await fetch(API+'/api/workspaces/'+w.id+'/projects',{method:'POST',headers:H,body:JSON.stringify({name:'Chapter 1'})})).json(); return {wid:w.id,pid:r.id,n:1,created:true}}""", API)
        url = f"{BASE}/workspace/{info['wid']}/project/{info['pid']}"
        pg.goto(url, wait_until="networkidle", timeout=45000); time.sleep(2.5)
        pg.screenshot(path=str(OUT / f"{PFX}-project-empty-{w}.png"))
        r = dict(w=w, url_ok=pg.url.endswith(info["pid"]))
        r["hscroll"] = pg.evaluate("document.documentElement.scrollWidth") > w
        r["sw"] = pg.evaluate("document.documentElement.scrollWidth")
        r["h1"] = pg.locator("h1").first.inner_text()
        r["welcome"] = pg.get_by_text("Welcome to").count()
        r["small_targets"] = pg.evaluate(SMALL)
        r["small_text"] = pg.evaluate(SMALLTXT)
        r["dropzone_text"] = ""
        # panel
        if w >= 1024:
            r["panel_inline"] = pg.locator("#pj-panel").is_visible()
        else:
            pg.get_by_role("button", name="Show resources panel").click(); time.sleep(0.5)
            r["panel_drawer"] = pg.locator("#pj-panel").is_visible()
        r["dropzone_text"] = pg.locator("#pj-up-hint").inner_text()
        pg.screenshot(path=str(OUT / f"{PFX}-project-panel-{w}.png"))
        if w < 1024:
            pg.keyboard.press("Escape"); time.sleep(0.4)
        # mode dropdown
        pg.get_by_role("button", name="Mode:", exact=False).click(); time.sleep(0.3)
        r["modes"] = [x.strip().split("\n")[0] for x in pg.locator("[role=option]").all_inner_texts()]
        pg.screenshot(path=str(OUT / f"{PFX}-project-modes-{w}.png"))
        pg.get_by_role("option", name="Research Advisor").click(); time.sleep(0.4)
        r["advisor_select"] = pg.locator("select").count()
        pg.get_by_role("button", name="Mode:", exact=False).click(); pg.get_by_role("option", name="Chat").click(); time.sleep(0.3)
        # chat nyata
        ta = pg.locator("textarea")
        ta.fill("What is a literature review?")
        pg.get_by_role("button", name="Send").click()
        t0 = time.time()
        while time.time() - t0 < 90:
            if pg.locator("[role=status][aria-busy=true]").count() == 0 and pg.get_by_text("Situdex", exact=True).count() > 0: break
            if pg.get_by_role("alert").count() > 0 and pg.locator("[role=status][aria-busy=true]").count() == 0: break
            time.sleep(2)
        time.sleep(1)
        r["chat_answer"] = pg.get_by_text("Situdex", exact=True).count() > 0
        r["chat_alert"] = [a[:80] for a in pg.get_by_role("alert").all_inner_texts()]
        r["chat_sec"] = round(time.time() - t0, 1)
        pg.screenshot(path=str(OUT / f"{PFX}-project-chat-{w}.png"))
        # sidebar menu (<768)
        if w < 768:
            pg.get_by_role("button", name="Open menu").click(); time.sleep(0.5)
            r["menu_projects"] = pg.locator("nav[aria-label=Projects] a").count()
            pg.screenshot(path=str(OUT / f"{PFX}-project-menu-{w}.png"))
        else:
            r["sidebar_projects"] = pg.locator("nav[aria-label=Projects] a").count()
        r["console_errors"] = errs[:5]
        res.append(r)
        ctx.close()
    b.close()
for r in res: print(json.dumps(r, ensure_ascii=False))
