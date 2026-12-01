# Parallax + tilt verification vs port 3111 (dev server, do not restart)
# RUN_ID=a75dbef4-d253-4679-a1a2-c93be0cb0e37
import json, sys
from playwright.sync_api import sync_playwright

BASE = "http://localhost:3111/"
OUT = "scripts/tmp-parallax-results.json"
results = {}

def rect(page, sel):
    return page.evaluate("s => { const e = document.querySelector(s); if (!e) return null; const r = e.getBoundingClientRect(); return {top: r.top, left: r.left, w: r.width, h: r.height}; }", sel)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 900}, device_scale_factor=2)
    page = ctx.new_page()
    page.goto(BASE, wait_until="networkidle")
    page.wait_for_timeout(1500)  # let mount animations settle

    TEXT = "[data-hero-parallax='text']"
    CARD = "[data-hero-parallax='card']"
    SEC = "section#top"

    # --- initial (scrollY=0): parallax must be identity ---
    r0 = rect(page, SEC)
    t0 = rect(page, TEXT); c0 = rect(page, CARD)
    sec_h = page.evaluate("() => document.querySelector('section#top').offsetHeight")
    results["initial"] = {"section_top": r0["top"], "text_top": t0["top"], "card_top": c0["top"], "section_h": sec_h}

    deltas = {}
    for y in (400, 800):
        page.evaluate(f"window.scrollTo(0, {y})")
        page.wait_for_timeout(250)
        t = rect(page, TEXT); c = rect(page, CARD)
        s = rect(page, SEC)
        # expected progress: (scrollY - secTopAtLoad) / secHeight
        deltas[y] = {
            "text_top": t["top"], "card_top": c["top"],
            "text_delta": round(t["top"] - t0["top"] + y, 2),  # remove scroll offset
            "card_delta": round(c["top"] - c0["top"] + y, 2),
            "progress": round(min(1, max(0, (y - r0["top"]) / sec_h)), 4),
        }
    results["scroll"] = deltas

    # --- tilt still works: hover center-right of panel, read matrix3d ---
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(300)
    panel = page.locator("[data-testid='hero-instrument-card']").bounding_box()
    before = page.evaluate("() => getComputedStyle(document.querySelector(\"[data-hero-panel]\")).transform")
    cx = panel["x"] + panel["width"] * 0.8
    cy = panel["y"] + panel["height"] * 0.2
    page.mouse.move(cx, cy, steps=5)
    page.wait_for_timeout(700)
    after = page.evaluate("() => getComputedStyle(document.querySelector(\"[data-hero-panel]\")).transform")
    results["tilt"] = {"before": before, "after": after}

    # scroll while hovering: parallax + tilt coexist
    page.evaluate("window.scrollTo(0, 800)")
    page.mouse.move(cx, cy, steps=1)  # keep pointer inside
    page.wait_for_timeout(300)
    ts = rect(page, TEXT); cs = rect(page, CARD)
    results["tilt_during_scroll"] = {
        "text_delta": round(ts["top"] - t0["top"] + 800, 2),
        "card_delta": round(cs["top"] - c0["top"] + 800, 2),
        "panel_transform": page.evaluate("() => getComputedStyle(document.querySelector(\"[data-hero-panel]\")).transform"),
    }

    # screenshots (also scroll positions)
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(400)
    page.screenshot(path="scripts/tmp-shot-hero-top.png", full_page=False)
    for y in (400, 800):
        page.evaluate(f"window.scrollTo(0, {y})")
        page.wait_for_timeout(400)
        page.screenshot(path=f"scripts/tmp-shot-hero-{y}.png", full_page=False)

    # --- reload stability ---
    page.reload(wait_until="networkidle")
    page.wait_for_timeout(1500)
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(400)
    t0b = rect(page, TEXT); c0b = rect(page, CARD)
    page.evaluate("window.scrollTo(0, 800)")
    page.wait_for_timeout(300)
    tb = rect(page, TEXT); cb = rect(page, CARD)
    results["reload"] = {
        "text_top_initial": t0b["top"], "card_top_initial": c0b["top"],
        "text_delta_800": round(tb["top"] - t0b["top"] + 800, 2),
        "card_delta_800": round(cb["top"] - c0b["top"] + 800, 2),
    }

    # --- reduced motion: parallax OFF ---
    ctx2 = b.new_context(viewport={"width": 1280, "height": 900},
                         reduced_motion="reduce", device_scale_factor=2)
    p2 = ctx2.new_page()
    p2.goto(BASE, wait_until="networkidle")
    p2.wait_for_timeout(1200)
    t0r = rect(p2, TEXT); c0r = rect(p2, CARD)
    p2.evaluate("window.scrollTo(0, 800)")
    p2.wait_for_timeout(300)
    tr = rect(p2, TEXT); cr = rect(p2, CARD)
    results["reduced_motion"] = {
        "text_delta_800": round(tr["top"] - t0r["top"] + 800, 2),
        "card_delta_800": round(cr["top"] - c0r["top"] + 800, 2),
    }
    ctx2.close()

    b.close()

# expected: text_delta ≈ progress*60, card_delta ≈ progress*(-90)
for y, d in results["scroll"].items():
    exp_t = round(d["progress"] * 60, 2)
    exp_c = round(d["progress"] * -90, 2)
    ok_t = abs(d["text_delta"] - exp_t) <= 1.0
    ok_c = abs(d["card_delta"] - exp_c) <= 1.0
    print(f"y={y}: progress={d['progress']} text_delta={d['text_delta']} (exp {exp_t}) {'OK' if ok_t else 'FAIL'} | card_delta={d['card_delta']} (exp {exp_c}) {'OK' if ok_c else 'FAIL'}")

print("tilt before:", results["tilt"]["before"])
print("tilt after :", results["tilt"]["after"])
print("tilt during scroll:", results["tilt_during_scroll"])
print("reload:", results["reload"])
print("reduced_motion:", results["reduced_motion"])

with open(OUT, "w") as f:
    json.dump(results, f, indent=2)
print("saved", OUT)
