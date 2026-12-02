# Rev2 auth QA — computed styles: token values + input state borders (fix)
# RUN_ID=496429eb-7995-424f-9475-b219eed3c7c5
import json, pathlib
from playwright.sync_api import sync_playwright

BASE = "http://localhost:3111"
OUT = pathlib.Path("docs/reconstruction/auth")

notes = {}
with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    pg = ctx.new_page()
    pg.goto(f"{BASE}/signup", wait_until="networkidle")
    pg.wait_for_timeout(800)

    # tokens scoped on .ax-shell (§4)
    notes["tokens"] = pg.eval_on_selector(".ax-shell", "el => { const s = getComputedStyle(el); return {paper: s.getPropertyValue('--paper').trim(), paperPanel: s.getPropertyValue('--paper-panel').trim(), hairline: s.getPropertyValue('--hairline').trim()}; }")
    # resolved colors used on key elements
    notes["page-bg"] = pg.eval_on_selector(".ax-shell", "el => getComputedStyle(el).backgroundColor")
    notes["brand-bg"] = pg.eval_on_selector(".ax-brand", "el => getComputedStyle(el).backgroundColor")
    notes["hairline-resolved"] = pg.eval_on_selector(".ax-brand", "el => getComputedStyle(el).borderLeftColor")

    wrap = "#ax-signup-email"
    def computed(sel, extra=""):
        return pg.eval_on_selector(sel, "el => { const s = getComputedStyle(el" + extra + "); return {borderColor: s.borderColor, borderWidth: s.borderWidth, backgroundColor: s.backgroundColor, color: s.color}; }")
    # state borders live on .ax-input-wrap
    row = lambda: pg.eval_on_selector("#ax-signup-email", "el => el.closest('.ax-input-wrap').id = 'w-email', el.closest('.ax-input-wrap')") or None
    pg.evaluate("document.querySelector('#ax-signup-email').closest('.ax-input-wrap').id = 'w-email'")
    notes["input-default"] = computed("#w-email")
    pg.hover("#ax-signup-email"); pg.wait_for_timeout(250)
    notes["input-hover"] = computed("#w-email")
    pg.focus("#ax-signup-email"); pg.wait_for_timeout(250)
    notes["input-focus"] = computed("#w-email")
    # error: blur empty
    pg.fill("#ax-signup-email", "")
    pg.focus("#ax-signup-name"); pg.wait_for_timeout(400)
    notes["input-error"] = computed("#w-email")
    # disabled: confirm field
    notes["input-disabled"] = computed("#ax-signup-confirm")
    ctx.close(); browser.close()

pathlib.Path(OUT / "qa-notes-computed.json").write_text(json.dumps(notes, indent=2, ensure_ascii=False))
print(json.dumps(notes, indent=2))
