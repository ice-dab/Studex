# Rev2 auth QA — login tab order from first field + filled Enter submit
# RUN_ID=496429eb-7995-424f-9475-b219eed3c7c5
import json, pathlib
from playwright.sync_api import sync_playwright
BASE = "http://localhost:3111"; OUT = pathlib.Path("docs/reconstruction/auth")
notes = {}
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={"width": 1440, "height": 900}); pg = c.new_page()
    pg.goto(f"{BASE}/login", wait_until="networkidle"); pg.wait_for_timeout(2000)
    notes["active-after-settle"] = pg.evaluate("document.activeElement && (document.activeElement.id || document.activeElement.tagName)")
    order = []
    for i in range(14):
        pg.keyboard.press("Tab")
        info = pg.evaluate("(()=>{const a=document.activeElement;return a&&a!==document.body?{tag:a.tagName,id:a.id||null,text:(a.getAttribute('aria-label')||a.textContent||'').trim().slice(0,30)}:'END';})()")
        if info == "END": break
        order.append(info)
    notes["login-order"] = order
    reqs = []; pg.on("request", lambda r: reqs.append(r.url) if "/api/" in r.url else None)
    pg.fill("#ax-login-id", "t@u.edu"); pg.fill("#ax-login-pw", "pw12345678")
    pg.keyboard.press("Enter"); pg.wait_for_timeout(1500)
    notes["enter-filled-calls"] = reqs
    b.close()
pathlib.Path(OUT / "qa-notes-login-key.json").write_text(json.dumps(notes, indent=1))
print(json.dumps(notes, indent=1))
