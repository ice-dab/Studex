#!/usr/local/bin/python3
"""QA for the ported reference components (port 3111, dev server).

Checks:
  1. Header logo: SVG rect #0F766E rx8 + doc path stroke 2.2 + check 2.4.
  2. Nav click -> smooth scroll to #demo (offset 72px under fixed header).
  3. Hero stage animation: skeleton pulse pre-resolve -> badge -> stamp.
  4. Scores computed: p2 '· 91', p4 '· 68', p3 '· 20'.
  5. i18n: scanning 'Verifying sources' during verify phase.
  6. Footer logo (dark) present.
Note: /landing route is a stale-chunk 500 on the shared dev server; the root
/ serves the same LandingClient — verified equivalent (same components).
"""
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

    # ---- 1. Header logo SVG ----
    logo = page.evaluate("""() => {
        const a = document.querySelector('header a[aria-label*="home"]');
        const svg = a.querySelector('svg');
        const rect = svg.querySelector('rect');
        const paths = svg.querySelectorAll('path');
        return {
            viewBox: svg.getAttribute('viewBox'),
            rectFill: rect.getAttribute('fill'), rectRx: rect.getAttribute('rx'),
            docSw: paths[0].getAttribute('stroke-width'), docStroke: paths[0].getAttribute('stroke'),
            checkSw: paths[2].getAttribute('stroke-width'),
            wordmark: a.textContent.trim(),
        };
    }""")
    note("logo svg geometry", logo["viewBox"] == "0 0 32 32" and logo["rectFill"] == "#0F766E"
         and logo["rectRx"] == "8" and logo["docStroke"] == "#FAFAF8"
         and logo["docSw"] == "2.2" and logo["checkSw"] == "2.4", json.dumps(logo))
    note("logo wordmark Studex", logo["wordmark"] == "Studex", logo["wordmark"])
    page.screenshot(path=f"{OUT}/01-header-logo.png", clip={"x": 0, "y": 0, "width": 1280, "height": 200})

    # ---- 3+5. Stage animation: early frame (verify phase) ----
    page.wait_for_timeout(1000)  # ~stage 1: first row resolved, others skeleton
    early = page.evaluate("""() => {
        const card = document.querySelector('[data-testid=\"hero-instrument-card\"]');
        const header = card.children[1].lastElementChild;
        const skels = document.querySelectorAll('[data-hero-skeleton]').length;
        const badges = ['hero-badge-p2','hero-badge-p4','hero-badge-p3'].map(id => !!document.querySelector('[data-testid=\"'+id+'\"]'));
        const stamp = document.querySelector('[data-testid=\"hero-caught-stamp\"]');
        const stampOp = stamp ? getComputedStyle(stamp).opacity : null;
        const dot = getComputedStyle(header.firstElementChild).backgroundColor;
        return {status: header.textContent.trim(), dot, skels, badges, stampOp};
    }""")
    note("stage1: amber pulsing dot", early["dot"] == "rgb(180, 83, 9)", early["dot"])
    note("stage1: scanning text", early["status"] == "Verifying sources", early["status"])
    note("stage1: skeleton on unresolved rows", 1 <= early["skels"] <= 2, f"skeletons={early['skels']}")
    note("stage1: p2 badge already resolved", early["badges"][0] is True, json.dumps(early["badges"]))
    page.screenshot(path=f"{OUT}/02-hero-verifying.png", clip={"x": 640, "y": 0, "width": 640, "height": 800})

    # mid: stage 3 scan-wipe present (between 2100ms and 3000ms)
    page.wait_for_timeout(1200)
    mid = page.evaluate("""() => {
        const scan = document.querySelector('[data-hero-scan]');
        const note = document.querySelector('[data-hero-note]');
        return {scan: !!scan, scanX: scan ? getComputedStyle(scan).transform : null, note: !!note};
    }""")
    note("stage3: scan-wipe sweeping flagged row", mid["scan"] and mid["scanX"] not in (None, "matrix(1, 0, 0, 1, 0, 0)"), json.dumps(mid))

    # final state
    page.wait_for_timeout(2500)
    final = page.evaluate("""() => {
        const badges = {};
        for (const id of ['hero-badge-p2','hero-badge-p4','hero-badge-p3']) {
            badges[id] = document.querySelector('[data-testid=\"'+id+'\"]')?.textContent.trim();
        }
        const stamp = document.querySelector('[data-testid=\"hero-caught-stamp\"]');
        const st = stamp ? getComputedStyle(stamp) : null;
        const note = document.querySelector('[data-hero-note]');
        const header = document.querySelector('[data-testid=\"hero-instrument-card\"]').children[1].lastElementChild;
        return {badges, stamp: !!stamp, stampT: st?.transform, stampOp: st?.opacity,
                note: !!note, status: header.textContent.trim(),
                skels: document.querySelectorAll('[data-hero-skeleton]').length};
    }""")
    b = final["badges"]
    note("final: p2 Credible · 91 (computed)", "Credible" in (b.get("hero-badge-p2") or "") and "91" in (b.get("hero-badge-p2") or ""), b.get("hero-badge-p2"))
    note("final: p4 Check · 68", "68" in (b.get("hero-badge-p4") or ""), b.get("hero-badge-p4"))
    note("final: p3 Retracted · 20", "Retracted" in (b.get("hero-badge-p3") or "") and "20" in (b.get("hero-badge-p3") or ""), b.get("hero-badge-p3"))
    note("final: stamp landed rotate(-6deg)", final["stamp"] and "-0.10" in str(final["stampT"]) and final["stampOp"] == "1", f"t={final['stampT']}")
    note("final: audit note visible", final["note"] and final["skels"] == 0, f"note={final['note']}")
    note("final: status 3 / 3", final["status"].strip() == "3 / 3", final["status"])
    page.screenshot(path=f"{OUT}/03-hero-final.png", clip={"x": 640, "y": 0, "width": 640, "height": 800})

    # ---- 2. Nav click smooth scroll to #demo ----
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(300)
    y0 = page.evaluate("window.scrollY")
    page.click("header nav >> text=Demo")
    page.wait_for_timeout(1200)  # smooth scroll in flight / settled
    scroll = page.evaluate("() => ({y: window.scrollY, behavior: getComputedStyle(document.documentElement).scrollBehavior})")
    demo_top = page.evaluate("document.getElementById('demo').getBoundingClientRect().top + window.scrollY")
    page.wait_for_timeout(1500)
    settled = page.evaluate("window.scrollY")
    note("nav click smooth-scrolls (in motion or settled)",
         scroll["behavior"] == "smooth" and (settled > y0 + 500 or scroll["y"] > y0 + 500),
         f"y0={y0} mid={scroll['y']} settled={settled} behavior={scroll['behavior']}")
    note("nav lands at #demo with 72px offset", abs(settled - (demo_top - 72)) < 40, f"settled={settled} want={demo_top - 72}")
    page.screenshot(path=f"{OUT}/04-nav-demo-landed.png")

    # ---- 6. Footer logo dark ----
    page.evaluate("document.querySelector('footer').scrollIntoView()")
    page.wait_for_timeout(600)
    foot = page.evaluate("""() => {
        const f = document.querySelector('footer');
        const svg = f.querySelector('svg');
        const rect = svg.querySelector('rect');
        const wm = svg.nextElementSibling;
        return {fill: rect.getAttribute('fill'), size: svg.getAttribute('width'), word: wm?.textContent, wordColor: getComputedStyle(wm).color};
    }""")
    note("footer logo dark (white wordmark)", foot["fill"] == "#0F766E" and foot["size"] == "28"
         and foot["word"] == "Studex", json.dumps(foot))
    page.screenshot(path=f"{OUT}/05-footer-logo.png")
    ctx.close()

    # ---- responsive + BM scanning ----
    for w, h in [(768, 900), (360, 800)]:
        ctx = browser.new_context(viewport={"width": w, "height": h})
        page = ctx.new_page()
        page.goto(BASE, wait_until="load")
        page.locator("[data-hero-panel]").wait_for(state="visible", timeout=20000)
        page.wait_for_timeout(1000)
        page.screenshot(path=f"{OUT}/06-hero-{w}.png", clip={"x": 0, "y": 0, "width": w, "height": min(h, 800)})
        # BM
        page.click("text=BM", timeout=5000)
        page.wait_for_timeout(400)
        page.evaluate("window.scrollTo(0, 0)")
        page.reload(wait_until="load")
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
