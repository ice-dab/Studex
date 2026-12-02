# probe: paint order — is brand actually ABOVE the old parked form? use elementFromPoint at old form center
# RUN_ID=496429eb-7995-424f-9475-b219eed3c7c5
from playwright.sync_api import sync_playwright
BASE = "http://localhost:3111"
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={"width": 1440, "height": 900}); pg = c.new_page()
    pg.goto(f"{BASE}/login", wait_until="networkidle"); pg.wait_for_timeout(1500)
    pg.click(".ax-switch .ax-link")
    for _ in range(8):
        st = pg.evaluate("""(() => {
          // point at center of the OLD (login) form's half: x=360,y=450 while brand is over it
          const el = document.elementFromPoint(360, 450);
          const brand = document.querySelector('.ax-brand');
          const brandX = Math.round(brand.getBoundingClientRect().x);
          const coveredBy = el ? (el.closest('.ax-brand') ? 'brand' : (el.closest('.ax-form-old') ? 'old-form' : (el.closest('.ax-form-col') ? 'new-form' : el.tagName))) : null;
          return {brandX, coveredBy};
        })()""")
        print(st)
        pg.wait_for_timeout(100)
    b.close()
