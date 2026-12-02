# probe: confirm prevChildrenRef never updates -> parked old form is stale (correct old form)
# and confirm old form unmounts after sweep
# RUN_ID=496429eb-7995-424f-9475-b219eed3c7c5
import json, pathlib
from playwright.sync_api import sync_playwright
BASE = "http://localhost:3111"
notes = {}
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={"width": 1440, "height": 900}); pg = c.new_page()
    pg.goto(f"{BASE}/login", wait_until="networkidle"); pg.wait_for_timeout(1500)
    pg.click("text=Sign up")
    seen = []
    for _ in range(14):
        st = pg.evaluate("(() => { const o = document.querySelector('.ax-form-old'); return o ? {h1: o.querySelector('.ax-headline')?.textContent, links: o.querySelectorAll('.ax-link').length} : null; })()")
        seen.append(st); pg.wait_for_timeout(80)
    pg.wait_for_timeout(800)
    after = pg.evaluate("(() => { const o = document.querySelector('.ax-form-old'); return o ? 'still mounted' : 'unmounted'; })()")
    notes["old_form_trace"] = seen
    notes["after_sweep"] = after
    b.close()
print("old form headlines during sweep:", [s and s["h1"] for s in seen])
print("after sweep:", after)
