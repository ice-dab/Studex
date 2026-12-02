# Rev2 auth QA — screenshots + input states + strength + confirm + terms (part A)
# RUN_ID=496429eb-7995-424f-9475-b219eed3c7c5
import json, pathlib
from playwright.sync_api import sync_playwright

BASE = "http://localhost:3111"
OUT = pathlib.Path("docs/reconstruction/auth")
OUT.mkdir(parents=True, exist_ok=True)

notes = {}
def rec(k, v):
    notes.setdefault(k, []).append(v)

with sync_playwright() as p:
    browser = p.chromium.launch()
    # ---- 1. full screenshots 1440 + 390, login AND signup ----
    for vw, name in [(1440, "1440"), (390, "390")]:
        ctx = browser.new_context(viewport={"width": vw, "height": 860 if vw == 390 else 900})
        pg = ctx.new_page()
        pg.goto(f"{BASE}/login", wait_until="networkidle")
        pg.wait_for_timeout(900)
        pg.screenshot(path=str(OUT / f"login-{name}.png"), full_page=True)
        pg.goto(f"{BASE}/signup", wait_until="networkidle")
        pg.wait_for_timeout(900)
        pg.screenshot(path=str(OUT / f"signup-{name}.png"), full_page=True)
        # overflow check
        ov = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        rec("overflow", {name: ov})
        ctx.close()

    # ---- 2. five input states at 1440 (signup email field as specimen) ----
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    pg = ctx.new_page()
    pg.goto(f"{BASE}/signup", wait_until="networkidle")
    pg.wait_for_timeout(800)

    def snap(tag):
        el = pg.query_selector(".ax-form")
        assert el is not None
        el.screenshot(path=str(OUT / f"state-{tag}.png"))

    snap("default")
    # hover
    pg.hover("#ax-signup-email")
    pg.wait_for_timeout(250)
    snap("hover")
    # focus
    pg.focus("#ax-signup-email")
    pg.wait_for_timeout(250)
    snap("focus")
    # error (blur empty)
    pg.focus("#ax-signup-email")
    pg.keyboard.press("Tab")
    pg.wait_for_timeout(400)
    err = pg.eval_on_selector("#ax-signup-email-error", "el => el && el.textContent")
    aria_inv = pg.eval_on_selector("#ax-signup-email", "el => el.getAttribute('aria-invalid')")
    aria_desc = pg.eval_on_selector("#ax-signup-email", "el => el.getAttribute('aria-describedby')")
    snap("error")
    rec("state-error", {"text": err, "aria-invalid": aria_inv, "aria-describedby": aria_desc})
    # disabled (confirm field before password typed)
    disabled_val = pg.eval_on_selector("#ax-signup-confirm", "el => el.disabled")
    eye_disabled = pg.eval_on_selector(".ax-eye-disabled", "el => el.disabled")
    eye_tabindex = pg.eval_on_selector(".ax-eye-disabled", "el => el.tabIndex")
    rec("state-disabled", {"confirm-disabled": disabled_val, "eye-disabled": eye_disabled, "eye-tabindex": eye_tabindex})
    # CSS computed styles for the 5 states (border-color / background)
    def computed(sel):
        return pg.eval_on_selector(sel, "el => { const s = getComputedStyle(el); return {borderColor: s.borderColor, borderWidth: s.borderWidth, backgroundColor: s.backgroundColor, color: s.color}; }")
    wrap = "#ax-signup-email"
    wrap_err = ".ax-input-error .ax-input"
    rec("computed-default", computed(wrap))
    pg.hover("#ax-signup-email"); pg.wait_for_timeout(200)
    rec("computed-hover", computed(wrap))
    pg.focus("#ax-signup-email"); pg.wait_for_timeout(200)
    rec("computed-focus", computed(wrap))
    rec("computed-error", computed(wrap_err))
    rec("computed-disabled", computed("#ax-signup-confirm"))

    # ---- 3. strength meter 4 levels ----
    strength_seq = ["abc", "abcdefgh", "Abcdefgh1", "Abcdefghijk1!"]
    for pw in strength_seq:
        pg.fill("#ax-signup-pw", "")
        pg.fill("#ax-signup-pw", pw)
        pg.wait_for_timeout(300)
        on = pg.eval_on_selector_all(".ax-strength-seg.ax-strength-on", "els => els.length")
        label = pg.eval_on_selector(".ax-strength-label", "el => el.textContent")
        rec("strength", {"pw": pw, "segments_on": on, "label": label.strip()})
    pg.screenshot(path=str(OUT / "strength-levels.png"))

    # ---- 4. confirm mismatch + disabled ----
    pg.fill("#ax-signup-pw", "Abcdefgh1!")
    pg.wait_for_timeout(200)
    # enabled now?
    rec("confirm-enabled-after-pw", pg.eval_on_selector("#ax-signup-confirm", "el => el.disabled"))
    pg.fill("#ax-signup-confirm", "Different9!")
    pg.focus("#ax-signup-pw")  # blur confirm by focusing elsewhere
    pg.wait_for_timeout(400)
    confirm_err = pg.eval_on_selector("#ax-signup-confirm-error", "el => el && el.textContent")
    rec("confirm-mismatch", {"text": confirm_err,
        "aria-invalid": pg.eval_on_selector("#ax-signup-confirm", "el => el.getAttribute('aria-invalid')")})
    pg.screenshot(path=str(OUT / "confirm-mismatch.png"))

    # ---- 5. unchecked Terms error on submit ----
    pg.fill("#ax-signup-name", "Test User")
    pg.fill("#ax-signup-email", "test@uni.edu")
    pg.fill("#ax-signup-pw", "Abcdefgh1!")
    pg.fill("#ax-signup-confirm", "Abcdefgh1!")
    pg.click("button.ax-submit-green")
    pg.wait_for_timeout(600)
    terms_err = pg.eval_on_selector("#ax-terms-error", "el => el && el.textContent")
    terms_aria = pg.eval_on_selector(".ax-terms input", "el => el.getAttribute('aria-invalid')")
    rec("terms-unchecked", {"text": terms_err, "aria-invalid": terms_aria})
    pg.screenshot(path=str(OUT / "terms-unchecked.png"))

    # ---- 9. computed token values ----
    tok = pg.evaluate("(() => { const s = getComputedStyle(document.documentElement); return {paper: s.getPropertyValue('--paper'), paperPanel: s.getPropertyValue('--paper-panel'), hairline: s.getPropertyValue('--hairline')}; })()")
    rec("tokens", tok)

    # keyboard path + tab order (login)
    pg.goto(f"{BASE}/login", wait_until="networkidle")
    pg.wait_for_timeout(700)
    pg.keyboard.press("Tab")
    order = []
    for _ in range(14):
        info = pg.evaluate("(() => { const a = document.activeElement; return a ? {tag: a.tagName, id: a.id || null, label: a.getAttribute('aria-label') || a.textContent.trim().slice(0, 40)} : null; })()")
        if info is None:
            break
        order.append(info)
        pg.keyboard.press("Tab")
    rec("tab-order-login", order)
    # Enter submit with invalid (empty) fields -> required errors / no network
    reqs = []
    pg.on("request", lambda r: reqs.append(r.url) if "/api/" in r.url else None)
    pg.focus("#ax-login-id")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(600)
    rec("enter-submit-network-calls", reqs)
    pg.fill("#ax-login-id", "test@uni.edu")
    pg.fill("#ax-login-pw", "secret123")
    reqs.clear()
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(1200)
    rec("enter-submit-valid-calls", [u for u in reqs])
    # space toggles checkbox (signup)
    pg.goto(f"{BASE}/signup", wait_until="networkidle")
    pg.wait_for_timeout(700)
    before = pg.eval_on_selector(".ax-terms input", "el => el.checked")
    # tab to checkbox
    pg.eval_on_selector(".ax-terms input", "el => el.focus()")
    pg.keyboard.press("Space")
    pg.wait_for_timeout(200)
    after = pg.eval_on_selector(".ax-terms input", "el => el.checked")
    rec("space-checkbox", {"before": before, "after": after})

    # ---- 7. reduced motion ----
    ctx2 = browser.new_context(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
    pg2 = ctx2.new_page()
    pg2.goto(f"{BASE}/login", wait_until="networkidle")
    pg2.wait_for_timeout(800)
    pg2.screenshot(path=str(OUT / "reduced-motion-login.png"), full_page=True)
    # switch to signup via link, verify no curtain (crossfade only) + a11y tree sane
    pg2.click("text=Sign up")
    pg2.wait_for_timeout(900)
    url_after = pg2.url
    pg2.screenshot(path=str(OUT / "reduced-motion-signup.png"), full_page=True)
    sweep = pg2.eval_on_selector(".ax-shell", "el => el.className")
    rec("reduced-motion", {"url-after-click": url_after, "shell-class": sweep})
    ctx2.close()
    ctx.close()
    browser.close()

pathlib.Path(OUT / "qa-notes-a.json").write_text(json.dumps(notes, indent=2, ensure_ascii=False))
print("PART A OK")
print(json.dumps(notes, indent=2, ensure_ascii=False)[:3000])
