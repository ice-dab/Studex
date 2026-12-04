#!/usr/bin/env python3
# M8 live QA: 390/768/1440. Login -> halaman baru -> screenshot, hscroll, console, sentuh<44, state.
import os, sys, json, time
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = "https://situdex.space"
D = os.path.expanduser("~/.hermes/cache/scratch/situdex-e2e-prod-20261204")
EMAIL, PW = open(f"{D}/creds.tmp").read().split()
OUT = Path.home() / "workspace/p0/evidence"; OUT.mkdir(parents=True, exist_ok=True)
SMALL = """()=>[...document.querySelectorAll('a,button,input:not([type=file]),select,textarea,[role=button]')].filter(e=>{const r=e.getBoundingClientRect();const cs=getComputedStyle(e);return r.width>0&&r.height>0&&cs.visibility!='hidden'&&!e.closest('[aria-hidden=true],.sr-only')&&!e.classList.contains('sr-only')&&(r.height<44||r.width<44)}).map(e=>(e.tagName+':'+(e.getAttribute('aria-label')||e.textContent||'').trim().slice(0,30)+':'+Math.round(e.getBoundingClientRect().width)+'x'+Math.round(e.getBoundingClientRect().height)))"""
res = {}
PDF = Path(D) / "files"
def api(pg, m, path, body=None):
    return pg.evaluate("""async ([m,p,b])=>{const t=localStorage.getItem('studex-token');const H={Authorization:'Bearer '+t};if(b)H['Content-Type']='application/json';
      const r=await fetch('https://api.situdex.space'+p,{method:m,headers:H,body:b?JSON.stringify(b):undefined});let j=null;try{j=await r.json()}catch{} return {status:r.status,json:j}}""", [m, path, body])

with sync_playwright() as p:
    b = p.chromium.launch()
    for w, h in ((390, 844), (768, 1024), (1440, 900)):
        ctx = b.new_context(viewport={"width": w, "height": h})
        pg = ctx.new_page(); pg.set_default_timeout(30000)
        errs = []
        pg.on("console", lambda m: errs.append(m.text[:160]) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append("PAGEERR " + str(e)[:160]))
        pg.goto(BASE + "/login", wait_until="networkidle")
        pg.locator("input[type=email], input[type=text]").first.fill(EMAIL)
        pg.locator("input[type=password]").first.fill(PW)
        pg.get_by_role("button", name="Sign in").click()
        pg.wait_for_load_state("networkidle"); time.sleep(2)
        r = {}
        for name, path in (("dash", "/dashboard"), ("workspace", "/workspace"), ("library", "/library"), ("settings", "/settings"), ("converter", "/tools/pdf"), ("transcribe", "/transcriber"), ("history", "/history")):
            pg.goto(BASE + path, wait_until="networkidle"); time.sleep(1.2)
            r[name] = {"hscroll": pg.evaluate("document.documentElement.scrollWidth-document.documentElement.clientWidth"),
                       "small": pg.evaluate(SMALL)[:6],
                       "lang_switch": pg.locator("[aria-label='Language'],select[aria-label*='anguage']").count()}
            if w == 1440 and name == "dash":
                r[name]["nav"] = pg.locator("nav[aria-label=Main] a").all_inner_texts()
            pg.screenshot(path=str(OUT / f"m8-{name}-{w}.png"), full_page=False)
        # hero: pop-up converter (upload pdf kecil)
        pg.goto(BASE + "/tools/pdf", wait_until="networkidle")
        sample = next(iter(sorted(PDF.glob("*.pdf"))), None)
        if sample:
            pg.set_input_files("#pdf-convert-file-input", str(sample)); time.sleep(1.5)
            r["popup_convert"] = {"open": pg.locator("dialog[open]").count(), "radios": pg.locator("dialog[open] input[type=radio]").count(),
                                  "disabled": pg.locator("dialog[open] input[type=radio]:disabled").count(), "hscroll": pg.evaluate("document.documentElement.scrollWidth-document.documentElement.clientWidth"),
                                  "small": pg.evaluate(SMALL)[:6]}
            pg.screenshot(path=str(OUT / f"m8-popup-convert-{w}.png"))
            pg.keyboard.press("Escape"); time.sleep(0.4)
            r["popup_convert"]["closed_by_esc"] = pg.locator("dialog[open]").count() == 0
        # settings akun dialog
        pg.goto(BASE + "/settings", wait_until="networkidle"); time.sleep(1)
        pg.get_by_role("button", name="Delete account").first.click(); time.sleep(0.6)
        r["acct_dialog"] = {"open": pg.locator("dialog[open]").count(), "pw": pg.locator("dialog[open] input[type=password]").count()}
        pg.screenshot(path=str(OUT / f"m8-acct-dialog-{w}.png"))
        pg.get_by_role("button", name="Cancel").click(); time.sleep(0.3)
        # workspace delete dialog + General card
        ws = api(pg, "GET", "/api/workspaces")["json"]["workspaces"]
        wid = ws[0]["id"]
        pg.goto(f"{BASE}/workspace/{wid}", wait_until="networkidle"); time.sleep(1.5)
        r["ws_detail"] = {"general_card": pg.locator("text=General").count(), "hscroll": pg.evaluate("document.documentElement.scrollWidth-document.documentElement.clientWidth"), "small": pg.evaluate(SMALL)[:6]}
        pg.screenshot(path=str(OUT / f"m8-ws-detail-{w}.png"), full_page=False)
        pg.get_by_role("button", name="Delete workspace").first.click(); time.sleep(0.6)
        r["ws_delete_dialog"] = {"open": pg.locator("dialog[open]").count()}
        pg.screenshot(path=str(OUT / f"m8-ws-delete-{w}.png"))
        pg.get_by_role("button", name="Cancel").click(); time.sleep(0.3)
        # B1/B2 UI: proyek kosong sementara
        pr = api(pg, "POST", f"/api/workspaces/{wid}/projects", {"name": f"m8-qa-{w}"})
        pid = pr["json"]["id"]
        pg.goto(f"{BASE}/workspace/{wid}/project/{pid}", wait_until="networkidle"); time.sleep(1.5)
        pg.locator("button[aria-haspopup='listbox']").first.click(); time.sleep(0.4)
        pg.get_by_role("option", name="Literature Search").click()
        pg.locator("textarea").first.fill("ecommerce payment security"); pg.keyboard.press("Enter")
        t0 = time.time(); lit = None
        while time.time() - t0 < 60:
            if pg.locator("button:has-text('Save to project')").count() > 0: lit = "papers"; break
            if pg.locator("[role=alert]:visible").count() > 0: lit = "ALERT:" + pg.locator("[role=alert]:visible").first.inner_text()[:80]; break
            time.sleep(1)
        r["B1_literature"] = lit
        pg.screenshot(path=str(OUT / f"m8-B1-literature-{w}.png"))
        # B2 chat
        pg.locator("button[aria-haspopup='listbox']").first.click(); time.sleep(0.4)
        pg.get_by_role("option", name="Chat").first.click()
        pg.locator("textarea").first.fill("What are common threats in ecommerce security?"); pg.keyboard.press("Enter")
        t0 = time.time(); ch = None
        while time.time() - t0 < 60:
            if pg.locator("text=Situdex").count() > 0 and pg.locator("[aria-busy=true]").count() == 0: ch = "answered"; break
            time.sleep(1)
        body = pg.locator("main").inner_text()
        r["B2_chat"] = {"state": ch, "has_sources_block": "Sources" in body, "has_general_label": ("general answer" in body) or ("jawapan umum" in body) or ("fallback" in body)}
        pg.screenshot(path=str(OUT / f"m8-B2-chat-{w}.png"))
        api(pg, "DELETE", f"/api/workspaces/{wid}/projects/{pid}")
        r["console_errors"] = [e for e in errs][:8]
        res[w] = r
        ctx.close()
    b.close()
Path(OUT / "m8-live.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
print(json.dumps(res, indent=1, ensure_ascii=False)[:6000])
