# final curtains: full rects + z-index context for brand/new/old during sweep
# RUN_ID=496429eb-7995-424f-9475-b219eed3c7c5
import json, pathlib
from playwright.sync_api import sync_playwright
BASE = "http://localhost:3111"; OUT = pathlib.Path("docs/reconstruction/auth")
notes = {}
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={"width": 1440, "height": 900}); pg = c.new_page()
    pg.goto(f"{BASE}/login", wait_until="networkidle"); pg.wait_for_timeout(1500)
    pg.click("text=Sign up")
    for _ in range(12):
        st = pg.evaluate("""(() => {
          const r = el => { const b = el.getBoundingClientRect(); const s = getComputedStyle(el); return {x: Math.round(b.x), w: Math.round(b.width), z: s.zIndex, op: s.opacity, pos: s.position}; };
          const brand = document.querySelector('.ax-brand');
          const oldF = document.querySelector('.ax-form-old');
          const col = document.querySelector('.ax-form-col');
          return {brand: r(brand), old: oldF ? r(oldF) : null, col: r(col), path: location.pathname};
        })()""")
        notes.setdefault("s", []).append(st)
        pg.wait_for_timeout(90)
    b.close()
for i, s in enumerate(notes["s"]):
    br = s["brand"]; co = s["col"]; ol = s["old"]
    olds = "None" if ol is None else "x=%s w=%s z=%s op=%s pos=%s" % (ol["x"], ol["w"], ol["z"], ol["op"], ol["pos"])
    print("%2d path=%s brand(x=%s,w=%s,z=%s) newcol(x=%s,w=%s,z=%s,pos=%s) old=%s" % (i, s["path"], br["x"], br["w"], br["z"], co["x"], co["w"], co["z"], co["pos"], olds))
pathlib.Path(OUT / "qa-notes-curtain-final.json").write_text(json.dumps(notes, indent=1))
