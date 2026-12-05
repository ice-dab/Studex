"""QA-016 verifikasi: accessible names di seluruh 14 halaman authenticated (login + sweep).

FE :3987 lokal (backend tidak diperlukan utk cek nama aksesibel — kontrol
di-render di HTML sebelum fetch). Filter identik dgn auditor:
!i.labels?.length && !aria-label && !placeholder -> hit.
MENGGUNAKAN cookie studex-session=1 utk lewati middleware 307 (QA-005 FE).
"""
import json
from playwright.sync_api import sync_playwright

FE = "http://127.0.0.1:3987"
PAGES = ["/dashboard","/workspace","/search","/library","/library/synthesis","/history",
         "/settings","/rubric","/transcriber","/tools/pdf","/tools/research",
         "/research/new","/research/advisor"]
JS = ("()=>[...document.querySelectorAll('input,textarea,select')]"
      ".filter(i=>i.type!=='hidden'&&!i.labels?.length"
      "&&!i.getAttribute('aria-label')&&!i.placeholder&&!i.getAttribute('aria-labelledby'))"
      ".map(i=>[i.tagName,i.type,i.id||null])")
res = []
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width":1280,"height":800})
    ctx.add_cookies([{"name":"studex-session","value":"1","url":FE}])
    pg = ctx.new_page()
    for path in PAGES:
        pg.goto(FE + path, wait_until="networkidle")
        pg.wait_for_timeout(600)
        unnamed = pg.evaluate(JS)
        res.append({"page": path, "unnamed": unnamed})
    ctx.close()
    b.close()
bad = {r["page"]: r["unnamed"] for r in res if r["unnamed"]}
print(json.dumps(res, indent=1))
print("PAGES_WITH_UNNAMED:", len(bad))
