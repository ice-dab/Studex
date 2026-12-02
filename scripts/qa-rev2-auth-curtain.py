# Rev2 auth QA — curtain transition runtime probe (mid-sweep samples)
# RUN_ID=496429eb-7995-424f-9475-b219eed3c7c5
import json, pathlib
from playwright.sync_api import sync_playwright
BASE = "http://localhost:3111"; OUT = pathlib.Path("docs/reconstruction/auth")
notes = {}

with sync_playwright() as p:
    b = p.chromium.launch()
    c = b.new_context(viewport={"width": 1440, "height": 900})
    pg = c.new_page()
    pg.goto(f"{BASE}/login", wait_until="networkidle")
    pg.wait_for_timeout(1500)
    samples = []
    pg.click("text=Sign up")
    for delay in (100, 300, 450, 650, 850):
        pg.wait_for_timeout(delay if delay == 100 else delay - prev if False else 0)
        prev = delay
    # simpler: fixed-step sampling
    samples = []
    for _ in range(10):
        st = pg.evaluate("(() => { const brand = document.querySelector('.ax-brand'); const r = brand.getBoundingClientRect(); const anims = brand.getAnimations().map(a => ({state: a.playState, currentTime: a.currentTime, keyframes: a.effect && a.effect.getKeyframes && a.effect.getKeyframes().map(f => f.transform)})); const shell = document.querySelector('.ax-shell'); return {brandX: r.x, brandWidth: r.width, shellClass: shell.className, animations: anims, ariaBusy: document.querySelector('.ax-form-col').getAttribute('aria-busy')}; })()")
        samples.append(st)
        pg.wait_for_timeout(100)
    notes["login-to-signup-samples"] = samples
    c.close(); b.close()

pathlib.Path(OUT / "qa-notes-curtain.json").write_text(json.dumps(notes, indent=1))
for s in notes["login-to-signup-samples"]:
    print(f"x={s['brandX']:.0f} w={s['brandWidth']:.0f} busy={s['ariaBusy']} anim={len(s['animations'])} kf={s['animations'][0]['keyframes'] if s['animations'] else None}")
