#!/usr/local/bin/python3
"""RUN_ID=53482598-2693-41a7-b7a1-e75f7054feb1
Tilt amplitude (7/9deg) + hover shadow/scale validation vs dev server :3111.

Run: /usr/local/bin/python3 scripts/tmp-tilt-amplitude.py
"""
import json
import math

from playwright.sync_api import sync_playwright

BASE = "http://localhost:3111/landing"
OUT = "shots"
CHROME = ("/Users/khalisalfaruq/Library/Caches/ms-playwright/chromium-1234/chrome-mac-arm64/"
          "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing")


def panel_state(page):
    return page.evaluate(
        """() => {
        const el = document.querySelector('[data-hero-panel]');
        const cs = getComputedStyle(el);
        const t = new DOMMatrix(cs.transform);
        return {inline: el.style.transform, transform: cs.transform, boxShadow: cs.boxShadow,
                m13: t.m13, m23: t.m23};
    }"""
    )


def angles(state):
    # Inline transform is the string our rAF wrote: scale(s) rotateX(rx) rotateY(ry).
    import re
    m = re.match(r"scale\(([\d.]+)\) rotateX\((-?[\d.]+)deg\) rotateY\((-?[\d.]+)deg\)", state["inline"])
    if not m:
        return None
    return float(m.group(1)), float(m.group(2)), float(m.group(3))


def hero_clip(page):
    box = page.locator("#top").bounding_box()
    vw = page.viewport_size["width"]
    return {"x": 0, "y": 0, "width": vw, "height": min(int(box["y"] + box["height"]), 1200)}


results = []


def note(name, ok, detail):
    results.append((name, ok, detail))
    print(("PASS " if ok else "FAIL ") + name + " :: " + str(detail))


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME)
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    page.goto(BASE, wait_until="load")
    page.locator("[data-hero-panel]").wait_for(state="visible", timeout=20000)
    box = page.locator("[data-hero-panel]").bounding_box()
    x, y, w, h = box["x"], box["y"], box["width"], box["height"]

    # --- idle ---
    page.mouse.move(80, 500)
    page.wait_for_timeout(600)
    idle = panel_state(page)
    note("idle: identity transform", idle["transform"] in ("none", "matrix(1, 0, 0, 1, 0, 0)"),
         idle["transform"])
    note("idle: shadow 0_2px_8px rgba(26,26,26,0.06)", "2px 8px" in idle["boxShadow"] and "0.06" in idle["boxShadow"],
         idle["boxShadow"])
    page.screenshot(path=f"{OUT}/tmp-tilt-idle.png", clip=hero_clip(page))

    # --- hover TR corner ---
    page.mouse.move(x + w - 8, y + 8)
    page.wait_for_timeout(1200)  # settle: target + 400ms shadow transition
    tr = panel_state(page)
    s, rx, ry = angles(tr)
    note("TR: |rotateX| ~ 7deg", abs(abs(rx) - 7) < 1.0, f"rotateX={rx:+.2f}")
    note("TR: |rotateY| ~ 9deg", abs(abs(ry) - 9) < 1.0, f"rotateY={ry:+.2f}")
    note("TR: scale ~ 1.02", abs(s - 1.02) < 0.005, f"scale={s:.4f}")
    note("TR: shadow 0_12px_32px rgba(26,26,26,0.12)",
         "12px 32px" in tr["boxShadow"] and "0.12" in tr["boxShadow"], tr["boxShadow"])
    page.screenshot(path=f"{OUT}/tmp-tilt-hover-tr.png", clip=hero_clip(page))

    # --- hover BL corner ---
    page.mouse.move(x + 8, y + h - 8)
    page.wait_for_timeout(1200)
    bl = panel_state(page)
    s2, rx2, ry2 = angles(bl)
    note("BL: |rotateX| ~ 7deg", abs(abs(rx2) - 7) < 1.0, f"rotateX={rx2:+.2f}")
    note("BL: |rotateY| ~ 9deg", abs(abs(ry2) - 9) < 1.0, f"rotateY={ry2:+.2f}")
    note("BL: scale ~ 1.02", abs(s2 - 1.02) < 0.005, f"scale={s2:.4f}")
    note("BL: tilt direction opposite to TR", rx2 * rx < 0 and ry2 * ry < 0,
         f"TR=({rx:+.2f},{ry:+.2f}) BL=({rx2:+.2f},{ry2:+.2f})")
    page.screenshot(path=f"{OUT}/tmp-tilt-hover-bl.png", clip=hero_clip(page))

    # --- leave: smooth reset ~1s (same tolerance as hero-tilt.test.py) ---
    page.mouse.move(80, 500)
    page.wait_for_timeout(1200)
    off = panel_state(page)
    note("leave: transform settles to identity", abs(off["m13"]) < 0.01 and abs(off["m23"]) < 0.01,
         off["transform"])

    # --- parallax intact (card column moves on scroll) ---
    card = page.locator("[data-hero-parallax='card']")
    before = card.evaluate("el => getComputedStyle(el).transform")
    page.mouse.wheel(0, 800)
    page.wait_for_timeout(800)
    after = card.evaluate("el => getComputedStyle(el).transform")
    note("parallax: card column still translates on scroll", before != after, f"{before} -> {after}")

    # --- demo timeline intact (badge + stamp resolve after cycle) ---
    page.reload(wait_until="load")
    page.locator("[data-hero-panel]").wait_for(state="visible", timeout=20000)
    page.wait_for_timeout(3500)
    badges = page.locator("[data-hero-panel] [data-testid^='hero-badge-']").count()
    stamp = page.locator("[data-testid='hero-caught-stamp']").first.is_visible()
    note("demo: 3 badges + stamp after timeline", badges == 3 and stamp, f"badges={badges} stamp={stamp}")

    # --- reduced motion: tilt + hover off ---
    ctx.close()
    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
    page = ctx.new_page()
    page.goto(BASE, wait_until="load")
    page.locator("[data-hero-panel]").wait_for(state="visible", timeout=20000)
    box = page.locator("[data-hero-panel]").bounding_box()
    page.mouse.move(box["x"] + 30, box["y"] + 30)
    page.wait_for_timeout(900)
    rm = panel_state(page)
    note("reduced-motion: transform inert", rm["transform"] in ("none", "matrix(1, 0, 0, 1, 0, 0)"), rm["transform"])
    note("reduced-motion: shadow stays idle", "2px 8px" in rm["boxShadow"] and "0.06" in rm["boxShadow"],
         rm["boxShadow"])
    ctx.close()

    # --- touch 390: tilt + hover off ---
    ctx = browser.new_context(viewport={"width": 390, "height": 800}, has_touch=True, is_mobile=True)
    page = ctx.new_page()
    page.goto(BASE, wait_until="load")
    page.locator("[data-hero-panel]").wait_for(state="visible", timeout=20000)
    box = page.locator("[data-hero-panel]").bounding_box()
    page.touchscreen.tap(box["x"] + 40, box["y"] + 40)
    page.wait_for_timeout(700)
    tp = panel_state(page)
    note("touch: transform inert", tp["transform"] in ("none", "matrix(1, 0, 0, 1, 0, 0)"), tp["transform"])
    note("touch: shadow idle", "2px 8px" in tp["boxShadow"] and "0.06" in tp["boxShadow"], tp["boxShadow"])
    ctx.close()
    browser.close()

passed = sum(1 for _, ok, _ in results if ok)
print(f"\n{passed}/{len(results)} checks passed")
failed = [r for r in results if not r[1]]
if failed:
    print("FAILED:")
    for name, _, detail in failed:
        print(f" - {name}: {detail}")
    raise SystemExit(1)
