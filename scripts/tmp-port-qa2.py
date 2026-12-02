#!/usr/local/bin/python3
"""QA part 2: footer logo + nav offset + responsive (port 3111)."""
import json
from playwright.sync_api import sync_playwright

BASE = "http://localhost:3111/"
OUT = "shots/port-qa"
results = []


def note(name, ok, detail=""):
    results.append((name, ok))
    print(("PASS " if ok else "FAIL ") + name + (f" :: {detail}" if detail else ""))


with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    page = ctx.new_page()
    page.goto(BASE, wait_until="load")
    page.locator("[data-hero-panel]").wait_for(state="visible", timeout=20000)
    page.wait_for_timeout(1000)

    # ---- footer logo (dark) ----
    foot = page.evaluate("""() => {
        const f = document.querySelector('footer');
        const svgs = Array.from(f.querySelectorAll('svg'));
        const svg = svgs.find(s => s.querySelector('rect[fill="#0F766E"]'));
        const rect = svg.querySelector('rect');
        const wm = svg.nextElementSibling;
        return {found: !!svg, fill: rect.getAttribute('fill'), size: svg.getAttribute('width'),
                word: wm ? wm.textContent : null, wordColor: wm ? getComputedStyle(wm).color : null};
    }""")
    note("footer logo dark", foot["fill"] == "#0F766E" and foot["size"] == "28" and foot["word"] == "Studex", json.dumps(foot))
    page.evaluate("document.querySelector('footer').scrollIntoView({block: 'end'})")
    page.wait_for_timeout(800)
    page.screenshot(path=f"{OUT}/05-footer-logo.png")

    # ---- nav offset check (scroll-margin applies to scrollIntoView) ----
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(400)
    demo_top = page.evaluate("document.getElementById('demo').getBoundingClientRect().top + window.scrollY")
    page.click("header nav >> text=Demo")
    page.wait_for_timeout(2000)
    settled = page.evaluate("window.scrollY")
    # scroll-margin-top 72px => element top sits at viewport 72
    demo_viewport_top = page.evaluate("document.getElementById('demo').getBoundingClientRect().top")
    note("nav lands with 72px clearance under header", abs(demo_viewport_top - 72) < 30, f"demo_top_in_viewport={demo_viewport_top} settled={settled} want≈72")
    page.screenshot(path=f"{OUT}/04-nav-demo-landed.png")
    ctx.close()

    # ---- responsive + BM ----
    for w, h in [(768, 900), (360, 800)]:
        ctx = browser.new_context(viewport={"width": w, "height": h})
        page = ctx.new_page()
        page.goto(BASE, wait_until="load")
        page.locator("[data-hero-panel]").wait_for(state="visible", timeout=20000)
        page.wait_for_timeout(1000)
        page.screenshot(path=f"{OUT}/06-hero-{w}.png", clip={"x": 0, "y": 0, "width": w, "height": min(h, 800)})
        # mobile: toggle BM via the mobile menu (lang toggle hidden under lg)
        try:
            if w < 1024:
                page.click("header button[aria-controls='l2-mobile-menu']", timeout=5000)
                page.wait_for_timeout(300)
                page.click("#l2-mobile-menu button:has-text('BM')", timeout=5000)
                page.click("header button[aria-controls='l2-mobile-menu']", timeout=5000)
            else:
                page.click("header button:has-text('BM')", timeout=5000)
        except Exception as e:
            print("lang toggle click failed:", e)
        page.wait_for_timeout(500)
        page.evaluate("window.scrollTo(0, 0)")
        page.reload(wait_until="load")
        page.locator("[data-hero-panel]").wait_for(state="visible", timeout=20000)
        page.wait_for_timeout(1000)
        bm = page.evaluate("""() => {
            const card = document.querySelector('[data-testid=\"hero-instrument-card\"]');
            return card.children[1].lastElementChild.textContent.trim();
        }""")
        note(f"[{w}] BM scanning text", bm == "Mengesahkan sumber", bm)
        page.screenshot(path=f"{OUT}/07-hero-bm-{w}.png", clip={"x": 0, "y": 0, "width": w, "height": min(h, 800)})
        ctx.close()
    browser.close()

passed = sum(1 for _, ok in results if ok)
print(f"\n{passed}/{len(results)} checks passed")
failed = [n for n, ok in results if not ok]
if failed:
    print("FAILED:")
    for n in failed:
        print(" -", n)
    raise SystemExit(1)
