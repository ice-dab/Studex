# DOM probe: track old-form during sweep (opacity/visibility/position) + brand z
# RUN_ID=496429eb-7995-424f-9475-b219eed3c7c5
import json, pathlib
from playwright.sync_api import sync_playwright
BASE = "http://localhost:3111"; OUT = pathlib.Path("docs/reconstruction/auth")
notes = {}
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={"width": 1440, "height": 900}); pg = c.new_page()
    pg.goto(f"{BASE}/login", wait_until="networkidle"); pg.wait_for_timeout(1500)
    pg.click("text=Sign up")
    samples = []
    for _ in range(12):
        st = pg.evaluate("""(() => {
          const old = document.querySelector('.ax-form-old');
          const col = document.querySelector('.ax-form-col');
          const brand = document.querySelector('.ax-brand');
          return {
            old: old ? {cls: old.className, z: getComputedStyle(old).zIndex, opacity: getComputedStyle(old).opacity, visible: getComputedStyle(old).visibility} : null,
            col: col ? {cls: col.className, z: getComputedStyle(col).zIndex} : null,
            brandZ: getComputedStyle(brand).zIndex,
          };
        })()""")
        samples.append(st)
        pg.wait_for_timeout(90)
    notes["samples"] = samples
    b.close()
for i, s in enumerate(notes["samples"]):
    print(i, "brandZ=", s["brandZ"], "old=", (s["old"] or {}).get("cls"), (s["old"] or {}).get("z"), "col=", s["col"]["cls"], s["col"]["z"])
pathlib.Path(OUT / "qa-notes-curtain-dom.json").write_text(json.dumps(notes, indent=1))
