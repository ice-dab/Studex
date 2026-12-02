# Rev2 auth QA — full tab order login: start from before email field
# RUN_ID=496429eb-7995-424f-9475-b219eed3c7c5
import json, pathlib
from playwright.sync_api import sync_playwright
BASE = "http://localhost:3111"; OUT = pathlib.Path("docs/reconstruction/auth")
notes = {}
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={"width": 1440, "height": 900}); pg = c.new_page()
    pg.goto(f"{BASE}/login", wait_until="networkidle"); pg.wait_for_timeout(2000)
    # shift-tab backward from the settle focus point to enumerate the full visual order
    back = []
    for i in range(8):
        pg.keyboard.press("Shift+Tab")
        info = pg.evaluate("(()=>{const a=document.activeElement;return a&&a!==document.body?{tag:a.tagName,id:a.id||null,text:(a.getAttribute('aria-label')||a.textContent||'').trim().slice(0,30)}:'END';})()")
        if info == "END": break
        back.append(info)
    notes["login-shift-tab"] = back
    b.close()
print(json.dumps(notes, indent=1))
pathlib.Path(OUT / "qa-notes-shifttab.json").write_text(json.dumps(notes, indent=1))
