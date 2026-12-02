# probe v3: click via role button
# RUN_ID=496429eb-7995-424f-9475-b219eed3c7c5
from playwright.sync_api import sync_playwright
BASE = "http://localhost:3111"
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={"width": 1440, "height": 900}); pg = c.new_page()
    pg.goto(f"{BASE}/login", wait_until="networkidle"); pg.wait_for_timeout(1500)
    pg.click(".ax-switch .ax-link")   # "Sign up" button in switch line
    seen = []
    for _ in range(12):
        st = pg.evaluate("(() => { const o = document.querySelector('.ax-form-old'); const b = document.querySelector('.ax-brand'); return {old: o ? (o.querySelector('.ax-headline') && o.querySelector('.ax-headline').textContent) : null, brandX: Math.round(b.getBoundingClientRect().x)}; })()")
        seen.append(st); pg.wait_for_timeout(80)
    for s in seen:
        print(s)
