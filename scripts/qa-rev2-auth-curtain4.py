# probe: which form is parked old vs new during sweep + brand origin
# RUN_ID=496429eb-7995-424f-9475-b219eed3c7c5
import json, pathlib
from playwright.sync_api import sync_playwright
BASE = "http://localhost:3111"; OUT = pathlib.Path("docs/reconstruction/auth")
notes = {}

JS = """(() => {
  const h1 = el => el ? el.querySelector('.ax-headline')?.textContent : null;
  const brand = document.querySelector('.ax-brand');
  const oldF = document.querySelector('.ax-form-old');
  const col = document.querySelector('.ax-form-col');
  return {
    path: location.pathname,
    brandX: Math.round(brand.getBoundingClientRect().x),
    oldH1: h1(oldF), newH1: h1(col),
    oldCls: oldF ? oldF.className : null,
  };
})()"""

with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={"width": 1440, "height": 900}); pg = c.new_page()
    pg.goto(f"{BASE}/login", wait_until="networkidle"); pg.wait_for_timeout(1500)
    # login -> signup
    pg.click("text=Sign up")
    s1 = []
    for _ in range(10):
        s1.append(pg.evaluate(JS)); pg.wait_for_timeout(100)
    pg.wait_for_timeout(1200)
    # signup -> login
    pg.click("text=Sign in")
    s2 = []
    for _ in range(10):
        s2.append(pg.evaluate(JS)); pg.wait_for_timeout(100)
    notes["login_to_signup"] = s1
    notes["signup_to_login"] = s2
    b.close()

for tag, arr in notes.items():
    print("==", tag)
    for s in arr:
        print(f'  path={s["path"]} brandX={s["brandX"]} oldH1={s["oldH1"]!r} newH1={s["newH1"]!r} oldCls={s["oldCls"]}')
pathlib.Path(OUT / "qa-notes-curtain-forms.json").write_text(json.dumps(notes, indent=1))
