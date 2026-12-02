#!/usr/bin/env python3
"""Functional + a11y verification of redesigned auth (logic preserved, keyboard, reduced motion)."""
import asyncio
from playwright.async_api import async_playwright

BASE = "http://localhost:3111"

async def main():
    results = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch()

        # 1. Keyboard path on login: Tab order follows visual order, Enter submits.
        pg = await b.new_page(viewport={"width": 1440, "height": 900})
        await pg.goto(f"{BASE}/login", wait_until="networkidle")
        await pg.wait_for_timeout(600)
        # collect focus sequence
        seq = []
        for _ in range(8):
            cls = await pg.evaluate("document.activeElement.className")
            tag = await pg.evaluate("document.activeElement.tagName")
            seq.append(f"{tag}.{cls}")
            await pg.keyboard.press("Tab")
        print("focus-sequence:", " > ".join(seq[:6]))

        # 2. auth request preserved: submit triggers POST /api/login
        reqs = []
        pg.on("request", lambda r: reqs.append((r.method, r.url)) if "/api/" in r.url else None)
        await pg.fill("#ax-login-id", "qa@uni.edu")
        await pg.fill("#ax-login-pw", "wrongpass")
        await pg.click(".ax-submit-ink")
        await pg.wait_for_timeout(1500)
        api_calls = [r for r in reqs if "login" in r[1] or "signup" in r[1]]
        print("api-calls:", api_calls)
        # error surfaced via aria-live
        err = await pg.text_content(".ax-error")
        print("error-msg:", repr(err))

        # 3. labels bound for/id + autocomplete attributes
        a11y = await pg.evaluate("""() => {
          const out = [];
          document.querySelectorAll('.ax-form input').forEach(i => {
            const lb = document.querySelector(`label[for="${i.id}"]`);
            out.push({id: i.id, label: !!lb, ac: i.autocomplete, type: i.type});
          });
          return out;
        }""")
        for a in a11y:
            print("input:", a)
        h1s = await pg.evaluate("document.querySelectorAll('h1').length")
        print("h1-count:", h1s)
        orbit_hidden = await pg.evaluate("document.querySelector('.ax-orbits').getAttribute('aria-hidden')")
        print("orbits-aria-hidden:", orbit_hidden)

        # 4. signup API request: postSignup
        reqs2 = []
        pg2 = await b.new_page(viewport={"width": 1440, "height": 900})
        pg2.on("request", lambda r: reqs2.append((r.method, r.url)) if "/api/" in r.url else None)
        await pg2.goto(f"{BASE}/signup", wait_until="networkidle")
        await pg2.fill("#ax-signup-name", "QA Tester")
        await pg2.fill("#ax-signup-email", "qa@uni.edu")
        await pg2.fill("#ax-signup-pw", "Abcdefgh123!")
        await pg2.fill("#ax-signup-confirm", "Abcdefgh123!")
        await pg2.check(".ax-terms input")
        await pg2.click(".ax-submit-green")
        await pg2.wait_for_timeout(1500)
        print("signup-api-calls:", [r for r in reqs2 if "signup" in r[1]])

        # 5. reduced motion: no animation
        pg3 = await b.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
        await pg3.goto(f"{BASE}/signup", wait_until="networkidle")
        await pg3.wait_for_timeout(500)
        anim = await pg3.evaluate("""() => {
          const o = getComputedStyle(document.querySelector('.ax-orbits')).animationName;
          const p = getComputedStyle(document.querySelector('.ax-panel')).animationName;
          return {orbits: o, panel: p};
        }""")
        print("reduced-motion-animations:", anim)

        # 6. mismatch error on blur
        await pg3.fill("#ax-signup-pw", "Abcdefgh123!")
        await pg3.fill("#ax-signup-confirm", "different1!")
        await pg3.click("body", position={"x": 5, "y": 5})
        await pg3.wait_for_timeout(300)
        mm = await pg3.text_content("#ax-signup-confirm-error")
        print("mismatch-on-blur:", repr(mm))

        # 7. terms error on submit
        await pg3.fill("#ax-signup-name", "T")
        await pg3.fill("#ax-signup-email", "t@uni.edu")
        await pg3.fill("#ax-signup-pw", "Abcdefgh123!")
        await pg3.fill("#ax-signup-confirm", "Abcdefgh123!")
        await pg3.click(".ax-submit-green")
        await pg3.wait_for_timeout(300)
        te = await pg3.text_content("#ax-terms-error")
        print("terms-error-on-submit:", repr(te))

        await b.close()

asyncio.run(main())
