# probe newForm WAAPI reveal animation actually runs during sweep
# RUN_ID=496429eb-7995-424f-9475-b219eed3c7c5
import json, pathlib
from playwright.sync_api import sync_playwright
BASE = "http://localhost:3111"; OUT = pathlib.Path("docs/reconstruction/auth")
notes = {}
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={"width": 1440, "height": 900}); pg = c.new_page()
    pg.goto(f"{BASE}/login", wait_until="networkidle"); pg.wait_for_timeout(1500)
    pg.click("text=Sign up")
    s = []
    for _ in range(10):
        st = pg.evaluate("""(() => {
          const col = document.querySelector('.ax-form-col');
          const anims = col.getAnimations().map(a => ({type: a.constructor.name, state: a.playState, ct: a.currentTime,
            kf: a.effect && a.effect.getKeyframes ? a.effect.getKeyframes().map(f => [f.opacity, f.transform]) : null}));
          return {anims};
        })()""")
        s.append(st); pg.wait_for_timeout(100)
    notes["newcol-animations"] = s
    b.close()
for i, st in enumerate(notes["newcol-animations"]):
    print(i, st["anims"])
pathlib.Path(OUT / "qa-notes-curtain-reveal.json").write_text(json.dumps(notes, indent=1))
