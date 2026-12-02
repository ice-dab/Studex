# probe v2 paint order: identify DIV at (360,450) during sweep
# RUN_ID=496429eb-7995-424f-9475-b219eed3c7c5
from playwright.sync_api import sync_playwright
BASE = "http://localhost:3111"
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={"width": 1440, "height": 900}); pg = c.new_page()
    pg.goto(f"{BASE}/login", wait_until="networkidle"); pg.wait_for_timeout(1500)
    pg.click(".ax-switch .ax-link")
    for _ in range(8):
        st = pg.evaluate("""(() => {
          const el = document.elementFromPoint(360, 450);
          const brand = document.querySelector('.ax-brand');
          const brandX = Math.round(brand.getBoundingClientRect().x);
          const path = [];
          let n = el;
          while (n && n !== document.body) { path.push(n.className || n.tagName); n = n.parentElement; }
          return {brandX, hit: el.className || el.tagName, ancestry: path.slice(0, 4).join(' < ')};
        })()""")
        print(st)
        pg.wait_for_timeout(110)
    b.close()
