#!/usr/bin/env python3
# M7r DOM bukti: computed border-radius kartu/tombol, kehadiran ikon chat/buku (path),
# teks kartu akun, menu akun — live situdex.space (RUN_ID=0eff2f53).
import os, json, time
from playwright.sync_api import sync_playwright

BASE = "https://situdex.space"
API = "https://api.situdex.space"
D = os.path.expanduser("~/.hermes/cache/scratch/situdex-e2e-prod-20261204")
EMAIL, PW = open(f"{D}/creds.tmp").read().split()

JS = """() => {
  const radii = {};
  const pick = (sel, label) => { const e = document.querySelector(sel); if (e) { const r = getComputedStyle(e).borderRadius; radii[label] = r; } };
  pick('.v2-card', 'v2-card');
  pick('.v2-btn', 'v2-btn');
  pick('.v2-chip', 'v2-chip');
  pick('.v2-input', 'v2-input');
  pick('#pj-panel section ul li', 'docs-item');
  pick('aside section ul button', 'quick-item');
  const bookIcons = [...document.querySelectorAll('svg path')].filter(p => (p.getAttribute('d')||'').includes('v-15A2.5')).length;
  const chatIcons = [...document.querySelectorAll('svg path')].filter(p => (p.getAttribute('d')||'').includes('M7.9 20A9 9 0 1 0')).length;
  const acct = [...document.querySelectorAll('aside button')].find(b => (b.getAttribute('aria-label')||'').startsWith('Account menu'));
  return { radii, bookIcons, chatIcons, acctText: acct ? acct.textContent.trim().replace(/\\s+/g,' ') : null, acctLabel: acct?.getAttribute('aria-label') };
}"""

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = b.new_context(viewport={"width": 1440, "height": 900})
    pg = ctx.new_page(); pg.set_default_timeout(30000)
    pg.goto(BASE + "/login", wait_until="networkidle")
    pg.locator("input[type=email], input[type=text]").first.fill(EMAIL)
    pg.locator("input[type=password]").first.fill(PW)
    pg.get_by_role("button", name="Sign in").click()
    pg.wait_for_load_state("networkidle"); time.sleep(2)
    info = pg.evaluate("""async (API)=>{const t=localStorage.getItem('studex-token');const H={Authorization:'Bearer '+t};
      const ws=(await (await fetch(API+'/api/workspaces',{headers:H})).json()).workspaces;
      for(const w of ws){const ps=(await (await fetch(API+'/api/workspaces/'+w.id+'/projects',{headers:H})).json()).projects;
        const hit=ps.find(x=>x.name==='M7r QA Rubric'); if(hit) return {wid:w.id,pid:hit.id}}
      return null}""", API)
    print("project:", bool(info))
    if info:
        pg.goto(f"{BASE}/workspace/{info['wid']}/project/{info['pid']}", wait_until="networkidle"); time.sleep(2)
        print("PROJECT PAGE:", json.dumps(pg.evaluate(JS)))
        # quick resources: doc muncul?
        print("quick_doc:", pg.get_by_role("button", name="M7r QA Rubric.md").count())
    # dashboard
    pg.goto(BASE + "/dashboard", wait_until="networkidle"); time.sleep(2)
    DASH = """() => {
      const acct = [...document.querySelectorAll('aside button')].find(b => (b.getAttribute('aria-label')||'').startsWith('Account menu'));
      const cards = document.querySelectorAll('main [class*="rounded-"]');
      const radii = [...new Set([...cards].map(c => getComputedStyle(c).borderRadius))].slice(0, 12);
      return { acctText: acct ? acct.textContent.trim().replace(/\\s+/g,' ') : null, radii };
    }"""
    print("DASHBOARD:", json.dumps(pg.evaluate(DASH)))
    # workspace list
    ws0 = pg.evaluate("""async (API)=>{const t=localStorage.getItem('studex-token');const H={Authorization:'Bearer '+t};
      const ws=(await (await fetch(API+'/api/workspaces',{headers:H})).json()).workspaces; return ws[0].id}""", API)
    pg.goto(f"{BASE}/workspace/{ws0}", wait_until="networkidle"); time.sleep(2)
    WS = """() => {
      const links = [...document.querySelectorAll("a[href*='/project/']")];
      const chat = links.filter(l => [...l.querySelectorAll('svg path')].some(p => (p.getAttribute('d')||'').includes('M7.9 20A9 9 0 1 0'))).length;
      const radii = [...new Set(links.map(l => getComputedStyle(l).borderRadius))];
      return { projects: links.length, withChatIcon: chat, cardRadius: radii };
    }"""
    print("WORKSPACE:", json.dumps(pg.evaluate(WS)))
    b.close()
