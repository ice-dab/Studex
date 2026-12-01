#!/usr/local/bin/python3
"""Scenario A–E validation for Studex hero 3D tilt + demo sequence.

Run: /usr/local/bin/python3 scripts/hero-tilt.test.py
Dev server must already run on http://localhost:3111/landing
"""
import json
from playwright.sync_api import sync_playwright

BASE = "http://localhost:3111/landing"
OUT = "shots"
results = []


def note(name, ok, detail):
    results.append((name, ok, detail))
    print(("PASS " if ok else "FAIL ") + name + " :: " + str(detail))


def panel_matrix(page):
    return page.evaluate(
        """() => {
        const el = document.querySelector('[data-hero-panel]');
        const t = new DOMMatrix(getComputedStyle(el).transform);
        return {m41: t.m41, m42: t.m42, m13: t.m13, m23: t.m23};
    }"""
    )


def is_identity(m):
    return abs(m["m41"]) < 0.5 and abs(m["m42"]) < 0.5 and abs(m["m13"]) < 0.01 and abs(m["m23"]) < 0.01


def hero_clip(page):
    box = page.locator("#top").bounding_box()
    vw = page.viewport_size["width"]
    return {"x": 0, "y": 0, "width": vw, "height": min(int(box["y"] + box["height"]), 1200)}


def wait_panel(page):
    page.locator("[data-hero-panel]").wait_for(state="visible", timeout=20000)


with sync_playwright() as p:
    browser = p.chromium.launch()

    # ---------- Scenario A: fresh load, first-frame initial state ----------
    for w, h in [(1440, 900), (768, 900), (390, 800)]:
        ctx = browser.new_context(viewport={"width": w, "height": h})
        page = ctx.new_page()
        page.goto(BASE, wait_until="load")
        wait_panel(page)
        page.screenshot(path=f"{OUT}/a-init-{w}.png", clip=hero_clip(page))
        init = page.evaluate(
            """() => {
            const panel = document.querySelector('[data-hero-panel]');
            const hero = document.querySelector('#top');
            const h1 = hero?.querySelector('h1')?.textContent ?? '';
            const cards = panel.querySelectorAll('[data-hero-card]');
            return {
                panel: !!panel,
                headline: /Credibility/i.test(h1) || /Kredibiliti/i.test(h1),
                cards: cards.length,
                stamp: !!panel.querySelector('[data-hero-stamp]'),
                metrics: hero?.querySelectorAll('dl dt').length ?? 0,
                query: (panel.querySelector('p.flex.h-11')?.textContent ?? '').trim(),
            };
        }"""
        )
        note(
            f"A init {w}: full composition at first frame",
            init["panel"]
            and init["headline"]
            and init["cards"] == 3
            and init["stamp"]
            and init["metrics"] == 3
            and len(init["query"]) > 10,
            json.dumps(init),
        )
        ctx.close()

    # ---------- Scenario B: idle (pointer outside panel) ----------
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    page.goto(BASE, wait_until="load")
    wait_panel(page)
    page.mouse.move(80, 500)
    page.wait_for_timeout(600)
    page.screenshot(path=f"{OUT}/b-idle.png", clip=hero_clip(page))
    m = panel_matrix(page)
    note("B idle: panel at natural position", is_identity(m), str(m))
    ctx.close()

    # ---------- Scenario C: pointer move -> 3D rotate, then reset ----------
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    page.goto(BASE, wait_until="load")
    wait_panel(page)
    box = page.locator("[data-hero-panel]").bounding_box()
    page.mouse.move(box["x"] + 12, box["y"] + 12)
    page.wait_for_timeout(900)
    page.screenshot(path=f"{OUT}/c-tilt-on.png", clip=hero_clip(page))
    on = panel_matrix(page)
    note(
        "C tilt: rotate3d (perspective) not translate",
        abs(on["m13"]) + abs(on["m23"]) > 0.01 and abs(on["m41"]) < 1.5 and abs(on["m42"]) < 1.5,
        str(on),
    )
    note("C tilt: meaningful rotation angle", (on["m13"] ** 2 + on["m23"] ** 2) ** 0.5 > 0.02, str(on))
    # Smooth interpolation: move to a NEW spot and sample immediately — the
    # spring is in flight during the first frames after the target changes.
    page.mouse.move(box["x"] + box["width"] - 30, box["y"] + 30)
    samples = [panel_matrix(page)]
    for _ in range(5):
        page.wait_for_timeout(100)
        samples.append(panel_matrix(page))
    note(
        "C tilt: smooth interpolation observed (progressive values, not a jump)",
        len({round(s["m13"], 3) for s in samples}) > 2,
        str([round(s["m13"], 3) for s in samples]),
    )
    # Different area -> opposite tilt direction.
    page.mouse.move(box["x"] + box["width"] - 12, box["y"] + box["height"] - 12)
    page.wait_for_timeout(900)
    opp = panel_matrix(page)
    note(
        "C tilt: direction responds to pointer area",
        (opp["m13"] > 0) != (on["m13"] > 0) or (opp["m23"] > 0) != (on["m23"] > 0),
        str(opp),
    )
    page.screenshot(path=f"{OUT}/c-tilt-opposite.png", clip=hero_clip(page))
    # Leave -> reset.
    page.mouse.move(200, 900)
    page.wait_for_timeout(1200)
    page.screenshot(path=f"{OUT}/c-reset.png", clip=hero_clip(page))
    off = panel_matrix(page)
    note("C reset: panel returns to original position", is_identity(off), str(off))
    ctx.close()

    # ---------- Scenario D: reload 2x, no flash / no overlap ----------
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    for i in (1, 2):
        errors = []

        def on_console(msg, _errors=errors):
            if msg.type == "error":
                _errors.append(msg.text)

        page.on("console", on_console)
        page.goto(BASE, wait_until="load")
        wait_panel(page)
        first = page.evaluate(
            """() => {
            const panel = document.querySelector('[data-hero-panel]');
            return {
                cards: panel.querySelectorAll('[data-hero-card]').length,
                opacity: getComputedStyle(panel).opacity,
                stamp: !!panel.querySelector('[data-hero-stamp]'),
            };
        }"""
        )
        page.screenshot(path=f"{OUT}/d-reload-{i}.png", clip=hero_clip(page))
        page.wait_for_timeout(9000)  # run through the full demo cycle
        end = page.evaluate(
            """() => ({
            panels: document.querySelectorAll('[data-hero-panel]').length,
            stamps: document.querySelectorAll('[data-hero-stamp]').length,
            cards: document.querySelectorAll('[data-hero-panel] [data-hero-card]').length,
        })"""
        )
        note(
            f"D reload #{i}: stable first frame (3 cards, stamp, opacity 1)",
            first["cards"] == 3 and first["stamp"] and float(first["opacity"]) == 1.0,
            str(first),
        )
        note(
            f"D reload #{i}: no duplicate/overlap after demo (1 panel, 1 stamp, 3 cards)",
            end["panels"] == 1 and end["stamps"] == 1 and end["cards"] == 3,
            str(end),
        )
        note(f"D reload #{i}: no console errors", len(errors) == 0, " | ".join(errors) or "clean")
        page.remove_listener("console", on_console)
    ctx.close()

    # ---------- Scenario E: touch / reduced-motion ----------
    ctx = browser.new_context(viewport={"width": 390, "height": 800}, has_touch=True, is_mobile=True)
    page = ctx.new_page()
    page.goto(BASE, wait_until="load")
    wait_panel(page)
    box = page.locator("[data-hero-panel]").bounding_box()
    page.touchscreen.tap(box["x"] + 40, box["y"] + 40)
    page.wait_for_timeout(700)
    m = panel_matrix(page)
    note("E touch 390: tilt disabled", is_identity(m), str(m))
    page.screenshot(path=f"{OUT}/e-touch-390.png")
    ctx.close()

    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
    page = ctx.new_page()
    page.goto(BASE, wait_until="load")
    wait_panel(page)
    page.wait_for_timeout(300)
    early = page.evaluate(
        "() => document.querySelectorAll('[data-hero-panel] [data-hero-card]').length"
    )
    page.mouse.move(900, 350)
    page.wait_for_timeout(800)
    m = panel_matrix(page)
    page.screenshot(path=f"{OUT}/e-reduced-motion.png", clip=hero_clip(page))
    note("E reduced-motion: full content immediately (no stagger wait)", early == 3, f"cards={early}")
    note("E reduced-motion: tilt disabled", is_identity(m), str(m))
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
