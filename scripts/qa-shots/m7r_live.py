#!/usr/bin/env python3
# M7r live QA: bukti browser live untuk keputusan sir 1-6 (390/768/1440).
# Login -> halaman proyek -> verifikasi radius/ikon/menu akun/quick resources/state dokumen.
# PFX=m7r untuk file m7r-*.png di ~/workspace/p0/evidence.
import os, sys, json, time
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = "https://situdex.space"
API = "https://api.situdex.space"
D = os.path.expanduser("~/.hermes/cache/scratch/situdex-e2e-prod-20261204")
EMAIL, PW = open(f"{D}/creds.tmp").read().split()
OUT = Path.home() / "workspace/p0/evidence"; OUT.mkdir(parents=True, exist_ok=True)
PFX = os.environ.get("PFX", "m7r")
res = []

SMALL = """()=>[...document.querySelectorAll('a,button,input:not([type=file]),select,textarea,[role=button],[role=tab],[role=menuitem],[role=menuitemradio]')].filter(e=>{const r=e.getBoundingClientRect();const cs=getComputedStyle(e);return r.width>0&&r.height>0&&cs.visibility!='hidden'&&!e.closest('[aria-hidden=true]')&&(r.height<44||r.width<44)}).map(e=>(e.tagName+':'+(e.getAttribute('aria-label')||e.textContent||'').trim().slice(0,30)+':'+Math.round(e.getBoundingClientRect().width)+'x'+Math.round(e.getBoundingClientRect().height)))"""
SMALLTXT = """()=>{const bad=[];const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;while(n=w.nextNode()){const t=n.textContent.trim();if(!t)continue;const e=n.parentElement;if(!e||e.closest('[aria-hidden=true],script,style,.sr-only'))continue;const r=e.getBoundingClientRect();if(!r.width||!r.height)continue;const fs=parseFloat(getComputedStyle(e).fontSize);if(fs<14)bad.push(t.slice(0,25)+':'+fs)}return bad.slice(0,8)}"""

def login(ctx, w):
    pg = ctx.new_page(); pg.set_default_timeout(30000)
    errs = []
    pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append("PAGEERR " + str(e)[:200]))
    pg.goto(BASE + "/login", wait_until="networkidle", timeout=45000)
    pg.locator("input[type=email], input[type=text]").first.fill(EMAIL)
    pg.locator("input[type=password]").first.fill(PW)
    pg.get_by_role("button", name="Sign in").click()
    pg.wait_for_load_state("networkidle", timeout=45000); time.sleep(2)
    return pg, errs

def find_project(pg, name=None):
    return pg.evaluate("""async ([API,name])=>{const t=localStorage.getItem('studex-token');const H={Authorization:'Bearer '+t,'Content-Type':'application/json'};
      const ws=(await (await fetch(API+'/api/workspaces',{headers:H})).json()).workspaces;
      for(const w of ws){const ps=(await (await fetch(API+'/api/workspaces/'+w.id+'/projects',{headers:H})).json()).projects;
        const hit=name?ps.find(p=>p.name===name):null; if(hit) return {wid:w.id,pid:hit.id,created:false};
        if(ps.length && !name) return {wid:w.id,pid:ps[0].id,created:false}}
      const w=ws[0]; const r=await (await (await fetch(API+'/api/workspaces/'+w.id+'/projects',{method:'POST',headers:H,body:JSON.stringify({name:name||'Chapter 1'})})).json()); return {wid:w.id,pid:r.id,created:true}}""", [API, name])

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)

    # ---------- 1440: page utama + states ----------
    for w, h in ((1440, 900), (768, 1024), (390, 844)):
        ctx = b.new_context(viewport={"width": w, "height": h})
        pg, errs = login(ctx, w)
        r = dict(w=w)
        # A. state GALAT dokumen: putus jaringan ke detail proyek lalu buka halaman
        info = find_project(pg, "M7r QA Rubric")
        url = f"{BASE}/workspace/{info['wid']}/project/{info['pid']}"
        ABORT = "**/api/workspaces/*/projects/*"
        pg.context.route(ABORT, lambda route: route.abort())
        pg.goto(url, wait_until="load", timeout=45000); time.sleep(2.5)
        r["err_state"] = [a[:90] for a in pg.get_by_role("alert").all_inner_texts()]
        if w == 1440: pg.screenshot(path=str(OUT / f"{PFX}-docs-error-{w}.png"))
        pg.context.unroute(ABORT)
        pg.reload(wait_until="networkidle"); time.sleep(2.5)

        # B. page normal
        r["hscroll"] = pg.evaluate("document.documentElement.scrollWidth") > w
        r["sw"] = pg.evaluate("document.documentElement.scrollWidth")
        # panel kanan
        if w < 1024:
            pg.get_by_role("button", name="Show resources panel").click(); time.sleep(0.5)
        # state KOSONG dokumen (proyek baru tanpa dokumen)
        r["docs_empty"] = pg.get_by_text("No documents yet", exact=True).count() > 0
        if r["docs_empty"]:
            pg.screenshot(path=str(OUT / f"{PFX}-docs-empty-{w}.png"))
        # Quick Resources: template suggestion bila belum ada dokumen instruksi
        r["quick_suggest"] = pg.get_by_text("No instruction document yet", exact=False).count() > 0
        # upload ditolak: tipe salah (klik dropzone -> file .exe)
        pg.locator("input[type=file]").first.set_input_files(
            {"name": "bad.exe", "mimeType": "application/octet-stream",
             "buffer": b"MZ dummy not a real exe"})
        time.sleep(1.5)
        r["err_type"] = [a[:120] for a in pg.get_by_role("alert").all_inner_texts()]
        # upload ditolak: ukuran > 25MB
        pg.locator("input[type=file]").first.set_input_files(
            {"name": "huge.pdf", "mimeType": "application/pdf",
             "buffer": b"%PDF-1.4 dummy" + b"0" * (26 * 1024 * 1024)})
        time.sleep(1.5)
        r["err_size"] = [a[:140] for a in pg.get_by_role("alert").all_inner_texts()]
        if w == 390:
            pg.screenshot(path=str(OUT / f"{PFX}-docs-reject-{w}.png"))
        # upload OK: dokumen instruksi (heuristik nama) + dokumen biasa
        md = ("# Proposal rubric\\n\\n**Grading criteria** (instruction document):\\n"
              "- Literature review 30%\\n- Methodology 30%\\n- Results 20%\\n- Writing 20%\\n").encode()
        pg.locator("input[type=file]").first.set_input_files(
            {"name": "M7r QA Rubric.md", "mimeType": "text/markdown", "buffer": md})
        t0 = time.time()
        while time.time() - t0 < 30:
            if "M7r QA Rubric.md" in pg.locator("#pj-d-h").inner_text(): break
            time.sleep(1)
        r["upload_ok"] = pg.get_by_text("M7r QA Rubric.md").count() > 0
        r["instr_quick"] = pg.get_by_text("M7r QA Rubric.md", exact=False).locator("..").get_by_role("button").count() if r["upload_ok"] else 0
        # klik quick -> composer mode assistant + doc terpilih
        if r["upload_ok"]:
            pg.get_by_role("button", name="M7r QA Rubric.md").first.click(); time.sleep(1)
            r["quick_mode"] = pg.get_by_role("button", name="Mode:", exact=False).inner_text().split("\n")[0]
        pg.screenshot(path=str(OUT / f"{PFX}-project-panel-{w}.png"))
        if w < 1024:
            pg.keyboard.press("Escape"); time.sleep(0.4)
        # menu akun (dropdown): buka + screenshot
        if w < 768:
            pg.get_by_role("button", name="Open menu").click(); time.sleep(0.5)
            r["proj_chat_icon"] = pg.locator("nav[aria-label=Projects] a svg").count() > 0
            pg.screenshot(path=str(OUT / f"{PFX}-project-menu-{w}.png"))
        else:
            r["proj_chat_icon"] = pg.locator("nav[aria-label=Projects] a svg").count() > 0
        pg.get_by_role("button", name="Account menu", exact=False).first.click(); time.sleep(0.5)
        r["menu_items"] = [x.strip() for x in pg.locator("[role=menuitem]").all_inner_texts()]
        r["lang_radio"] = pg.locator("[role=menuitemradio]").count()
        pg.keyboard.press("Escape"); time.sleep(0.3)
        r["menu_closed_esc"] = pg.locator("[role=menuitem]").count() == 0
        pg.get_by_role("button", name="Account menu", exact=False).first.click(); time.sleep(0.5)
        if w == 1440: pg.screenshot(path=str(OUT / f"{PFX}-account-menu-{w}.png"))
        pg.keyboard.press("Escape")
        r["small_targets"] = pg.evaluate(SMALL)
        r["small_text"] = pg.evaluate(SMALLTXT)
        r["free_plan_gone"] = pg.get_by_text("Free plan", exact=False).count() == 0
        r["console_errors"] = errs[:5]
        res.append(r)
        ctx.close()

    # ---------- dashboard: radius + kartu akun + empty state ----------
    for w, h in ((1440, 900), (390, 844)):
        ctx = b.new_context(viewport={"width": w, "height": h})
        pg, errs = login(ctx, w)
        pg.goto(BASE + "/dashboard", wait_until="networkidle", timeout=45000); time.sleep(2)
        pg.screenshot(path=str(OUT / f"{PFX}-dashboard-{w}.png"))
        r = dict(page="dashboard", w=w, hscroll=pg.evaluate("document.documentElement.scrollWidth") > w,
                 sw=pg.evaluate("document.documentElement.scrollWidth"),
                 plan=pg.get_by_text("Free plan", exact=False).count(),
                 console_errors=errs[:3])
        if w == 390:
            # mobile: buka drawer sidebar -> kartu akun -> menu
            pg.get_by_role("button", name="Open menu").first.click(); time.sleep(0.6)
            pg.get_by_role("button", name="Account menu", exact=False).first.click(); time.sleep(0.5)
            pg.screenshot(path=str(OUT / f"{PFX}-account-menu-{w}.png"))
            r["menu_items"] = [x.strip() for x in pg.locator("[role=menuitem]").all_inner_texts()]
        res.append(r)
        ctx.close()

    # ---------- workspace projects list (ikon chat kartu) + empty state buku ----------
    for w in (1440, 390):
        ctx = b.new_context(viewport={"width": w, "height": 844 if w == 390 else 900})
        pg, errs = login(ctx, w)
        info = find_project(pg)
        pg.goto(f"{BASE}/workspace/{info['wid']}", wait_until="networkidle", timeout=45000); time.sleep(2)
        pg.screenshot(path=str(OUT / f"{PFX}-workspace-projects-{w}.png"))
        res.append(dict(page="workspace", w=w, chat_icon=pg.locator("a[href*='/project/'] svg").count() > 0,
                        hscroll=pg.evaluate("document.documentElement.scrollWidth") > w))
        ctx.close()
    b.close()
for r in res: print(json.dumps(r, ensure_ascii=False))
