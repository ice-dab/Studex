# Wave 3: verify landing computed styles against brief tokens (DOM via playwright)
import json, re
from playwright.sync_api import sync_playwright

BASE = "http://localhost:3100"

brief = {
    "bg": "#FAF9F6", "primary": "#0F6E5D", "primary_hover": "#0C594B", "ink": "#18181B",
    "body": "#57534E", "muted": "#78716C", "input_bg": "#F6F5F1", "step_icon": "#E8F3F0",
    "credible": ["#EBF7F2", "#B8E2D0", "#0F6E5D"],
    "check": ["#FEF6E7", "#F2D29B", "#9A5B13"],
    "retracted": ["#FDF0F0", "#F2C2C2", "#B42318"],
    "active_pill": "#141413",
}

def rgb2hex(v):
    m = re.match(r"rgba?\((\d+),\s*(\d+),\s*(\d+)", v)
    if not m:
        return v
    r, g, b = (int(x) for x in m.groups())
    return f"#{r:02X}{g:02X}{b:02X}"

checks = []

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 900})
    pg.goto(BASE, wait_until="networkidle")

    # page bg
    bg = rgb2hex(pg.evaluate("getComputedStyle(document.body).backgroundColor"))
    checks.append(("page bg", bg, brief["bg"]))

    # eyebrow
    st = pg.eval_on_selector("main section:first-child p:first-of-type", "e => { const c = getComputedStyle(e); return {size: c.fontSize, weight: c.fontWeight, transform: c.textTransform, tracking: c.letterSpacing, color: c.color, text: e.innerText.slice(0,30)}; }")
    checks.append(("eyebrow size", st["size"], "11px"))
    checks.append(("eyebrow weight", st["weight"], "600"))
    checks.append(("eyebrow transform", st["transform"], "uppercase"))
    checks.append(("eyebrow tracking", st["tracking"], "0.88px (.08em)"))
    checks.append(("eyebrow color", rgb2hex(st["color"]), brief["primary"]))

    # hero h1
    hs = pg.eval_on_selector("h1", "e => { const c = getComputedStyle(e); return {size: c.fontSize, weight: c.fontWeight, lh: c.lineHeight, family: c.fontFamily, color: c.color}; }")
    checks.append(("h1 size", hs["size"], "46px (44-48)"))
    checks.append(("h1 weight", hs["weight"], "400"))
    checks.append(("h1 line-height", hs["lh"], f"{46*1.12:.2f}px (1.12)"))
    checks.append(("h1 serif", hs["family"][:30], "serif"))
    checks.append(("h1 color", rgb2hex(hs["color"]), brief["ink"]))
    em = pg.locator("h1 em").first
    ems = pg.eval_on_selector("h1 em", "e => { const c = getComputedStyle(e); return {style: c.fontStyle, color: c.color}; }")
    checks.append(("h1 italic", ems["style"], "italic"))
    checks.append(("h1 italic color", rgb2hex(ems["color"]), brief["primary"]))

    # nav height 64px
    navh = pg.evaluate("document.querySelector('header div').getBoundingClientRect().height")
    checks.append(("nav height", f"{navh}px", "64px"))

    # CTA text
    cta = pg.locator("header a.bg-teal").first.inner_text()
    checks.append(("nav CTA", cta, "Get early access"))

    # EN|BM toggle
    seg = pg.evaluate("Array.from(document.querySelectorAll('header button')).map(b => b.innerText.trim()).join('|')")
    checks.append(("seg toggle", seg, "contains EN|BM"))
    # CTA teal
    ctac = rgb2hex(pg.eval_on_selector("header a.bg-teal", "e => getComputedStyle(e).backgroundColor"))
    checks.append(("CTA bg", ctac, brief["primary"]))

    # demo card badges (3 tiers)
    tiers = {}
    for label in ["Credible", "Check venue", "Retracted"]:
        sel = {"Credible": "main ul span", "Check venue": "main ul span", "Retracted": "main ul span"}[label]
        span = pg.locator(f"main ul span:has-text('{label}')").last
        handle = span.element_handle()
        c = pg.evaluate("e => { const s = getComputedStyle(e); return {bg: s.backgroundColor, border: s.borderColor, color: s.color}; }", handle)
        tiers[label] = {k: rgb2hex(v) for k, v in c.items()}
    checks.append(("badge Credible", json.dumps(tiers["Credible"]), json.dumps(dict(zip(["bg", "border", "text"], brief["credible"])))))
    checks.append(("badge Check", json.dumps(tiers.get("Check venue", "MISSING")), json.dumps(dict(zip(["bg", "border", "text"], brief["check"])))))
    checks.append(("badge Retracted", json.dumps(tiers["Retracted"]), json.dumps(dict(zip(["bg", "border", "text"], brief["retracted"])))))

    # search box height 44px
    bx = pg.eval_on_selector("main [role=search] p", "e => { const c = getComputedStyle(e); return {h: e.getBoundingClientRect().height, bg: c.backgroundColor}; }")
    checks.append(("search box height", f"{bx['h']:.0f}px", "44px"))
    checks.append(("search box bg", rgb2hex(bx["bg"]), "F6F5F1 or FAF9F6"))

    # pills All/Credible/Check/Flagged
    pills = pg.locator("main [role=group] button").all_inner_texts()
    checks.append(("pills", "|".join(x.strip() for x in pills), "All|Credible|Check venue|Flagged"))
    # active pill dark
    ac = rgb2hex(pg.eval_on_selector("main [role=group] button[aria-pressed=true]", "e => getComputedStyle(e).backgroundColor"))
    checks.append(("active pill bg", ac, brief["active_pill"]))

    # how-it-works 3 cols gap 36px
    cols = pg.evaluate("() => { const s = document.querySelector('#how-it-works div'); if (!s) return 'no grid'; const c = getComputedStyle(s); return {cols: c.gridTemplateColumns, gap: c.gap, display: c.display}; }")
    checks.append(("hiw grid", json.dumps(cols), "3 cols, 36px gap"))

    # step icon badge bg E8F3F0
    ic = rgb2hex(pg.eval_on_selector("#how-it-works span.bg-teal-soft-landing", "e => getComputedStyle(e).backgroundColor"))
    checks.append(("step icon bg", ic, brief["step_icon"]))

    # subtitle color
    sub = rgb2hex(pg.eval_on_selector("main p.max-w-\\[540px\\]", "e => getComputedStyle(e).color"))
    checks.append(("subtitle color", sub, brief["body"]))

    b.close()

print(f"{'CHECK':28} {'ACTUAL':50} EXPECTED")
for name, actual, exp in checks:
    ok = "?"
    print(f"{name:28} {str(actual)[:50]:50} {exp}")
