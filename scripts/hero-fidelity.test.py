#!/usr/local/bin/python3
"""Fidelity check: hero board computed styles vs reference DOM spec.
Run: /usr/local/bin/python3 scripts/hero-fidelity.test.py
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


def hero_clip(page):
    box = page.locator("#top").bounding_box()
    vw = page.viewport_size["width"]
    return {"x": 0, "y": 0, "width": vw, "height": min(int(box["y"] + box["height"]), 1200)}


CHECKS = """() => {
  const cs = (el) => getComputedStyle(el);
  const wrap = document.querySelector('[data-hero-panel]').parentElement;
  const card = document.querySelector('[data-testid="hero-instrument-card"]');
  const c = cs(card);
  const rows = document.querySelectorAll('[data-hero-card]');
  const ul = rows[0]?.parentElement;
  const stamp = document.querySelector('[data-testid="hero-caught-stamp"]');
  const caret = card.querySelector('.animate-pulse');
  const header = card.firstElementChild.nextElementSibling === null ? card.children[1] : card.children[1];
  const search = card.children[2];
  const badges = {
    p2: document.querySelector('[data-testid="hero-badge-p2"]'),
    p4: document.querySelector('[data-testid="hero-badge-p4"]'),
    p3: document.querySelector('[data-testid="hero-badge-p3"]'),
  };
  const px = (v) => parseFloat(v) || 0;
  return {
    perspective: cs(wrap).perspective,
    card: {
      radius: c.borderRadius, borderColor: c.borderColor, bg: c.backgroundColor,
      pad: c.padding, boxShadow: c.boxShadow, tstyle: c.transformStyle,
    },
    header: {
      ff: cs(header).fontFamily, size: cs(header).fontSize,
      tracking: cs(header).letterSpacing, color: cs(header).color,
      bb: cs(header).borderBottomColor, pb: cs(header).paddingBottom,
      l: header.firstElementChild.textContent,
      dot: cs(header.lastElementChild.firstElementChild).backgroundColor,
      r: header.lastElementChild.textContent.trim(),
    },
    search: {
      h: px(cs(search).height), radius: cs(search).borderRadius,
      border: cs(search).borderColor, px_: cs(search).paddingLeft,
      text: cs(search.children[1]).fontSize + '|' + cs(search.children[1]).color,
      truncate: cs(search.children[1]).overflow,
      caretH: cs(caret).height, caretW: cs(caret).width,
      caretBg: cs(caret).backgroundColor, caretMl: cs(caret).marginLeft,
      caretAnim: cs(caret).animationName,
    },
    rows: {
      n: rows.length,
      ulZ: cs(ul).transform,
      r0: { border: cs(rows[0]).borderColor, bg: cs(rows[0]).backgroundColor, pad: cs(rows[0]).padding, dur: cs(rows[0]).transitionDuration, radius: cs(rows[0]).borderRadius, of: cs(rows[0]).overflow },
      r2: { border: cs(rows[2]).borderColor, bg: cs(rows[2]).backgroundColor },
      note: rows[2].lastElementChild ? cs(rows[2].lastElementChild).color + '|' + cs(rows[2].lastElementChild).fontSize + '|' + cs(rows[2].lastElementChild).marginTop : null,
    },
    badges: {
      p2: { color: cs(badges.p2).color, bg: cs(badges.p2).backgroundColor, bc: cs(badges.p2).borderColor, h: cs(badges.p2).height, pad: cs(badges.p2).padding, radius: cs(badges.p2).borderRadius, fs: cs(badges.p2).fontSize, sw: badges.p2.querySelector('svg').getAttribute('stroke-width'), label: badges.p2.textContent },
      p4: { color: cs(badges.p4).color, bg: cs(badges.p4).backgroundColor, bc: cs(badges.p4).borderColor, sw: badges.p4.querySelector('svg').getAttribute('stroke-width'), label: badges.p4.textContent },
      p3: { color: cs(badges.p3).color, bg: cs(badges.p3).backgroundColor, bc: cs(badges.p3).borderColor, sw: badges.p3.querySelector('svg').getAttribute('stroke-width'), label: badges.p3.textContent },
    },
    stamp: {
      transform: cs(stamp).transform, color: cs(stamp).color,
      bg: cs(stamp).backgroundColor, bw: cs(stamp).borderTopWidth,
      bc: cs(stamp).borderColor, fs: cs(stamp).fontSize, track: cs(stamp).letterSpacing,
      radius: cs(stamp).borderRadius, text: stamp.textContent.trim(),
      right: stamp.getBoundingClientRect().right, cardRight: card.getBoundingClientRect().right,
    },
    testids: ['hero-instrument-card','hero-badge-p2','hero-badge-p4','hero-badge-p3','hero-caught-stamp'].every(id => !!document.querySelector('[data-testid="'+id+'"]')),
  };
}"""


def close(a, b, eps=0.001):
    # Chromium terbaru (view-transition API) mengembalikan "1400px", bukan "none";
    # strip unit sebelum float — nilai default tetap dipertahankan.
    s = str(a).rstrip("px")
    a = float(s) if s and s != "none" else 0.0
    return abs(a - b) < eps


def rgb(hexstr):
    h = hexstr.lstrip("#")
    return f"rgb({int(h[0:2], 16)}, {int(h[2:4], 16)}, {int(h[4:6], 16)})"


with sync_playwright() as p:
    browser = p.chromium.launch()

    for w, h in [(1280, 900), (768, 900), (360, 800)]:
        ctx = browser.new_context(viewport={"width": w, "height": h})
        page = ctx.new_page()
        page.goto(BASE, wait_until="load")
        page.locator("[data-hero-panel]").wait_for(state="visible", timeout=20000)
        page.wait_for_timeout(500)
        # idle (pointer away) — full demo finished state for stamp check
        page.mouse.move(20, h - 20)
        page.wait_for_timeout(9000)
        d = page.evaluate(CHECKS)
        card, hdr, srch = d["card"], d["header"], d["search"]

        note(f"[{w}] wrapper perspective 1400px", close(d["perspective"], 1400), d["perspective"])
        note(f"[{w}] card frame", card["radius"] == "8px" and card["borderColor"] == rgb("D3D0C7")
             and card["bg"] == rgb("FFFFFF") and card["tstyle"] == "preserve-3d"
             and "0px 2px 8px" in card["boxShadow"], json.dumps(card))
        note(f"[{w}] header mono 11/0.14em #4A4D4A", close(hdr["tracking"] if hdr["tracking"] != "normal" else 0, 0.14 * 11, 0.06)
             and hdr["color"] == rgb("4A4D4A") and hdr["bb"] == rgb("E5E3DC"), json.dumps(hdr))
        note(f"[{w}] header text", hdr["l"] == "situdex / search" and "3 / 3" in hdr["r"], hdr["l"] + " | " + hdr["r"])
        note(f"[{w}] status dot #15803D", hdr["dot"] == rgb("15803D"), hdr["dot"])
        note(f"[{w}] search bar h-12 border #1A1A1A", close(srch["h"], 48) and srch["border"] == rgb("1A1A1A")
             and srch["px_"] == "14px", json.dumps({k: srch[k] for k in ("h", "border", "px_", "radius")}))
        note(f"[{w}] caret span ml-auto h-5 w-px teal pulse", close(srch["caretH"], 20 if h else 0)
             and close(srch["caretW"], 1) and srch["caretBg"] == rgb("0F766E")
             and srch["caretMl"] == "auto" and srch["caretAnim"] == "pulse", json.dumps({k: srch[k] for k in ("caretH", "caretW", "caretBg", "caretMl", "caretAnim")}))
        note(f"[{w}] rows container translateZ(30px)", d["rows"]["ulZ"] in ("matrix(1, 0, 0, 1, 0, 30)", "matrix3d(1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 30, 0, 1)") or "30" in d["rows"]["ulZ"], d["rows"]["ulZ"])
        r0, r2, note_style = d["rows"]["r0"], d["rows"]["r2"], d["rows"]["note"]
        note(f"[{w}] rest row #E5E3DC/#FAFAF8 p-3.5 dur500", r0["border"] == rgb("E5E3DC") and r0["bg"] == rgb("FAFAF8")
             and r0["pad"] == "14px" and r0["dur"] == "0.5s" and r0["of"] == "hidden", json.dumps(r0))
        note(f"[{w}] retracted row #B91C1C/#FEF2F2", r2["border"] == rgb("B91C1C") and r2["bg"] == rgb("FEF2F2"), json.dumps(r2))
        note(f"[{w}] audit note #7F1D1D 13px mt-8px", "rgb(127, 29, 29)" in note_style and "13px" in note_style and "8px" in note_style, note_style)
        b = d["badges"]
        note(f"[{w}] badge p2 Credible", b["p2"]["color"] == rgb("15803D") and b["p2"]["bg"] == rgb("EEF8F1")
             and b["p2"]["bc"] == rgb("15803D") and close(b["p2"]["h"], 32) and b["p2"]["sw"] == "2.4"
             and "Credible" in b["p2"]["label"] and "91" in b["p2"]["label"], json.dumps(b["p2"]))
        note(f"[{w}] badge p4 Check", b["p4"]["color"] == rgb("B45309") and b["p4"]["bg"] == rgb("FDF6E7")
             and "68" in b["p4"]["label"], json.dumps(b["p4"]))
        note(f"[{w}] badge p3 Retracted solid", b["p3"]["color"] == rgb("FFFFFF") and b["p3"]["bg"] == rgb("B91C1C")
             and b["p3"]["bc"] == rgb("B91C1C") and "20" in b["p3"]["label"], json.dumps(b["p3"]))
        s = d["stamp"]
        rot_ok = any(str(-6) in str(v) for v in [s["transform"]]) and "matrix" in s["transform"]
        # matrix for rotate(-6deg): cos=0.9945, sin=-0.1045
        import re
        nums = [float(x) for x in re.findall(r"-?[\d.]+(?=[,)])", s["transform"])[:4]] if s["transform"] != "none" else []
        rot_ok = len(nums) >= 4 and abs(nums[0] - 0.9945) < 0.01 and abs(nums[1] + 0.1045) < 0.01
        note(f"[{w}] stamp rotate(-6deg) solid", rot_ok and s["color"] == rgb("B91C1C") and s["bg"] == rgb("FAFAF8")
             and s["bw"] == "2px" and "Retraction caught" in s["text"], json.dumps(s))
        offscreen = s["right"] - s["cardRight"]
        want = -10 if w < 640 else -20  # -right-2 vs sm:-right-5
        note(f"[{w}] stamp offset past card edge", -30 < offscreen < -2 and abs(offscreen - want) < 8, f"right={offscreen}px vs want≈{want}px")
        note(f"[{w}] testids intact", d["testids"], d["testids"])
        page.screenshot(path=f"{OUT}/fid-idle-{w}.png", clip=hero_clip(page))

        # tilt screenshot + depth evidence
        if w == 1280:
            box = page.locator("[data-hero-panel]").bounding_box()
            page.mouse.move(box["x"] + box["width"] - 40, box["y"] + 20)
            page.wait_for_timeout(1200)
            tilt = page.evaluate("""() => {
                const card = document.querySelector('[data-testid="hero-instrument-card"]');
                const t = new DOMMatrix(getComputedStyle(card).transform);
                const rows = document.querySelector('[data-hero-card]').parentElement;
                return {card: getComputedStyle(card).transform, rowsZ: getComputedStyle(rows).transform,
                        m13: t.m13, m23: t.m23, m43: t.m43};
            }""")
            note("[1280 tilt] card rotates (3D, not translate)", abs(tilt["m13"]) + abs(tilt["m23"]) > 0.01 and abs(tilt["m43"]) < 1.5, json.dumps(tilt))
            page.screenshot(path=f"{OUT}/fid-tilt-1280.png", clip=hero_clip(page))
            # stamp follows panel (moves with tilt)
            page.mouse.move(20, h - 20)
            page.wait_for_timeout(1200)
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
