import json, struct, zlib, os, time, sys
from playwright.sync_api import sync_playwright
ROOT = "/Users/khalisalfaruq/Documents/project_tunedintech.com/Studex/.lead/w17fe"
SH = ROOT + "/shots"; os.makedirs(SH, exist_ok=True)
FRONT = "http://localhost:3119"; API = "http://127.0.0.1:8299"
TMP = os.environ.get("TMPDIR", "/tmp") + "/w17fe-files"; os.makedirs(TMP, exist_ok=True)

def png(path, w=64, h=64, pad=0):
    raw = b"".join(b"\x00" + bytes([30, 140, 110]) * w for _ in range(h))
    def ch(t, d): c = struct.pack(">I", len(d)) + t + d; return c + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    data = b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + ch(b"IDAT", zlib.compress(raw)) + ch(b"IEND", b"") + b"\0" * pad
    open(path, "wb").write(data)
png(TMP + "/ok.png")
png(TMP + "/big.png", pad=2 * 1024 * 1024 + 10)
open(TMP + "/fake.png", "wb").write(b"<html>not an image</html>")
open(TMP + "/note.txt", "wb").write(b"hello")

R = {"checks": {}, "hscroll": {}, "hit_under_44": {}, "console_errors": []}
def ck(name, ok, info=""):
    R["checks"][name] = bool(ok); print(("PASS " if ok else "FAIL ") + name, info)

MEASURE = """() => {
  const out = [];
  const sel = 'a[href], button, input:not([type=hidden]), select, textarea, [role=button], [role=switch]';
  document.querySelectorAll(sel).forEach(e => {
    const r = e.getBoundingClientRect(); const cs = getComputedStyle(e);
    if (cs.visibility === 'hidden' || cs.display === 'none' || r.width === 0 || r.height === 0) return;
    if (e.closest('[aria-hidden=true]') && !e.closest('[role=dialog]')) return;
    if (e.classList.contains('sr-only')) return;
    if (r.top > innerHeight + 5000) return;
    // checkbox switch: hit area = label
    let rr = r;
    if (e.type === 'checkbox' && e.labels && e.labels[0]) rr = e.labels[0].getBoundingClientRect();
    if (rr.height < 43.5 || (rr.width < 43.5 && e.tagName !== 'A')) out.push((e.getAttribute('data-testid') || e.tagName + ':' + (e.textContent||'').trim().slice(0,20)) + ' ' + Math.round(rr.width) + 'x' + Math.round(rr.height));
  });
  return out;
}"""
SMALLTEXT = """() => { const bad=[]; document.querySelectorAll('[data-testid=quiz] p, [data-testid=quiz] label, [data-testid=quiz] input, [data-testid=profile-form] p, [data-testid=profile-form] input, [data-testid=profile-form] label, [data-testid=profile-form] span').forEach(e=>{const r=e.getBoundingClientRect(); if(!r.width) return; const fs=parseFloat(getComputedStyle(e).fontSize); if (fs<11) bad.push(e.textContent.trim().slice(0,20)+':'+fs)}); return bad; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()
    page.on("console", lambda m: R["console_errors"].append(m.text+" @"+m.location.get("url","")[:70]) if m.type == "error" else None)
    page.on("pageerror", lambda e: R["console_errors"].append("pageerror: " + str(e)))
    api_calls = []
    page.on("request", lambda r: api_calls.append((r.method, r.url)))
    page.on("response", lambda r: R.setdefault("resp_ge400", []).append([r.status, r.url]) if r.status>=400 else None)
    page.on("requestfailed", lambda r: R.setdefault("reqfail", []).append([r.url[:60], str(r.failure)]))

    # --- signup baru
    email = f"qa{int(time.time())}@example.com"
    page.goto(FRONT + "/signup")
    page.fill("#ax-signup-name", "Aisyah Rahman"); page.fill("#ax-signup-email", email)
    page.fill("#ax-signup-pw", "password123"); page.fill("#ax-signup-confirm", "password123")
    page.check("input[type='checkbox']"); page.click("button[type='submit']")
    page.wait_for_url("**/onboarding", timeout=15000)
    ck("signup_to_onboarding", True, page.url)
    token = page.evaluate("localStorage.getItem('studex-token')")
    page.goto(FRONT + "/dashboard")
    page.wait_for_selector("[data-testid=quiz]", timeout=15000)
    ck("quiz_shows_after_signup", True)
    ck("quiz_5_steps", page.inner_text("[data-testid=quiz-step]").endswith("5") or "of 5" in page.inner_text("[data-testid=quiz-step]"), page.inner_text("[data-testid=quiz-step]"))
    ck("dashboard_not_blocked_visible", page.locator("main#w9-main").count() == 1)
    page.screenshot(path=SH + "/1280-quiz-step1.png")
    # a11y: dialog attrs
    ck("quiz_dialog_aria", page.get_attribute("[data-testid=quiz] [role=dialog]", "aria-labelledby") is not None)
    R["hit_under_44"]["quiz-1280"] = page.evaluate(MEASURE)

    # --- skip semua
    page.click("[data-testid=quiz-skip-all]")
    page.wait_for_selector("[data-testid=quiz]", state="detached", timeout=10000)
    ck("skip_all_closes", True)
    ob = page.evaluate("async ([a,t]) => (await fetch(a+'/api/me/onboarding',{headers:{Authorization:'Bearer '+t}})).json()", [API, token])
    ck("skip_all_done_true", ob["done"] is True, str(ob["done"]))
    page.reload(); page.wait_for_timeout(2500)
    ck("quiz_not_shown_again", page.locator("[data-testid=quiz]").count() == 0)
    ck("sidebar_initials_no_photo", page.locator("[data-testid=sidebar-initials]:visible").count() == 1 and page.inner_text("[data-testid=sidebar-initials]:visible") == "AR", page.inner_text("[data-testid=sidebar-initials]:visible"))

    # --- Settings: buka lagi kuis dari settings, isi nama + lahir
    page.goto(FRONT + "/settings"); page.wait_for_selector("[data-testid=profile-form]")
    ck("settings_no_error_without_photo", page.locator("[data-testid=set-av-error]").count() == 0)
    page.screenshot(path=SH + "/1280-settings-initial.png", full_page=True)
    page.click("[data-testid=open-quiz]"); page.wait_for_selector("[data-testid=quiz]")
    ck("quiz_reopen_from_settings", True)
    page.fill("[data-testid=q-name]", "Aisyah R"); page.click("[data-testid=quiz-next]")  # -> avatar
    page.wait_for_selector("[data-testid=quiz-q-avatar]")
    page.screenshot(path=SH + "/1280-quiz-avatar.png")
    page.click("[data-testid=quiz-skip]")  # skip avatar -> birth
    page.wait_for_selector("[data-testid=q-birth]")
    page.fill("[data-testid=q-birth]", "2000-05-17"); page.click("[data-testid=quiz-next]")
    page.wait_for_selector("[data-testid=q-level]"); page.select_option("[data-testid=q-level]", "undergraduate"); page.click("[data-testid=quiz-next]")
    page.wait_for_selector("[data-testid=q-field]"); page.fill("[data-testid=q-field]", "Computer Science")
    page.check("[data-testid=q-personalize]"); page.click("[data-testid=quiz-next]")
    page.wait_for_selector("[data-testid=quiz]", state="detached", timeout=10000)
    page.wait_for_timeout(500)
    ck("settings_prefilled_name", page.input_value("[data-testid=p-name]") == "Aisyah R", page.input_value("[data-testid=p-name]"))
    ck("settings_prefilled_birth", page.input_value("[data-testid=p-birth]") == "2000-05-17")
    age = page.inner_text("[data-testid=p-age]")
    import datetime; t = datetime.date.today(); exp = t.year - 2000 - ((t.month, t.day) < (5, 17))
    ck("settings_age_from_server", str(exp) in age, age)
    ck("settings_level_field", page.input_value("[data-testid=p-level]") == "undergraduate" and page.input_value("[data-testid=p-field]") == "Computer Science")
    ck("settings_personalize_checked", page.is_checked("[data-testid=p-personalize]"))
    ck("sidebar_displayname", "Aisyah" in page.inner_text("[aria-label=Account]:visible"))

    # --- PATCH partial: ubah nama saja, kirim body hanya display_name
    bodies = []
    page.on("request", lambda r: bodies.append(r.post_data) if r.method == "PATCH" else None)
    page.fill("[data-testid=p-name]", "Aisyah Rahman"); page.click("[data-testid=p-save]")
    page.wait_for_selector("[data-testid=p-saved]")
    ck("save_patch_partial", bodies and json.loads(bodies[-1]) == {"display_name": "Aisyah Rahman"}, str(bodies[-1:]))
    ck("save_success_state", True)

    # --- avatar: tipe salah (client), >2MB (client), file palsu (server 415), valid
    ab_calls = lambda: len([1 for m, u in api_calls if m == "POST" and u.endswith("/api/me/avatar")])
    n0 = ab_calls()
    page.set_input_files("[data-testid=set-av-file]", TMP + "/note.txt"); page.wait_for_selector("[data-testid=set-av-error]")
    ck("avatar_wrong_type_msg", "JPG" in page.inner_text("[data-testid=set-av-error]"), page.inner_text("[data-testid=set-av-error]"))
    page.set_input_files("[data-testid=set-av-file]", TMP + "/big.png"); page.wait_for_timeout(300)
    ck("avatar_big_msg", "2 MB" in page.inner_text("[data-testid=set-av-error]"), page.inner_text("[data-testid=set-av-error]"))
    ck("avatar_client_blocks_before_upload", ab_calls() == n0)
    page.set_input_files("[data-testid=set-av-file]", TMP + "/fake.png"); page.wait_for_timeout(1200)
    ck("avatar_fake_file_415_msg", ab_calls() == n0 + 1 and "JPG" in page.inner_text("[data-testid=set-av-error]"), page.inner_text("[data-testid=set-av-error]"))
    page.screenshot(path=SH + "/1280-settings-avatar-error.png", full_page=True)
    # 413 server (bypass client): kirim langsung
    st = page.evaluate("""async ([a,t]) => { const fd=new FormData(); fd.append('file', new File([new Uint8Array(2*1024*1024+50)],'x.png',{type:'image/png'})); return (await fetch(a+'/api/me/avatar',{method:'POST',headers:{Authorization:'Bearer '+t},body:fd})).status }""", [API, token])
    R["server_413_status"] = st
    page.set_input_files("[data-testid=set-av-file]", TMP + "/ok.png")
    page.wait_for_selector("[data-testid=sidebar-avatar]:visible", timeout=10000)
    ck("avatar_valid_shows_in_sidebar", page.locator("[data-testid=sidebar-avatar]:visible").count() == 1)
    src = page.get_attribute("[data-testid=sidebar-avatar]:visible", "src")
    ck("avatar_src_is_blob_no_token", src.startswith("blob:") and token not in src, src[:30])
    nat = page.evaluate("Array.from(document.querySelectorAll('[data-testid=sidebar-avatar]')).find(e=>e.offsetWidth>0).naturalWidth")
    ck("avatar_img_decoded", nat > 0, str(nat))
    ck("avatar_error_cleared_on_success", page.locator("[data-testid=set-av-error]").count() == 0)
    card = page.evaluate("(() => { const r=Array.from(document.querySelectorAll('[aria-label=Account]')).find(e=>e.offsetWidth>0).getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)] })()")
    R["account_card_with_avatar"] = card
    page.screenshot(path=SH + "/1280-settings-avatar.png", full_page=True)
    # tidak ada token di URL request
    ck("no_token_in_any_url", not any(token in u for _, u in api_calls))

    # --- navigasi antar halaman: avatar tetap, dot tidak regres
    page.goto(FRONT + "/dashboard"); page.wait_for_selector("[data-testid=nav-dot]:visible")
    ck("dot_present_dashboard", page.locator("[data-testid=nav-dot]:visible").count() == 1)
    page.wait_for_selector("[data-testid=sidebar-avatar]:visible", timeout=8000)
    sticky = page.evaluate("(() => { const c=Array.from(document.querySelectorAll('[aria-label=Account]')).find(e=>e.offsetWidth>0).getBoundingClientRect(); return Math.round(innerHeight - c.bottom) })()")
    R["account_card_bottom_gap_px"] = sticky
    ck("account_card_pinned_bottom", 0 <= sticky <= 40, str(sticky))

    # --- hapus avatar -> inisial
    page.goto(FRONT + "/settings"); page.wait_for_selector("[data-testid=profile-form]")
    page.click("text=Remove photo"); page.wait_for_selector("[data-testid=sidebar-initials]:visible", timeout=8000)
    ck("avatar_delete_back_to_initials", page.locator("[data-testid=sidebar-avatar]:visible").count() == 0)
    hasav = page.evaluate("async ([a,t]) => (await fetch(a+'/api/me/avatar',{headers:{Authorization:'Bearer '+t}})).status", [API, token])
    ck("avatar_server_404_after_delete", hasav == 404, str(hasav))

    # --- BM
    page.click("button[aria-pressed]:text-is('BM'):visible"); page.wait_for_timeout(300)
    ck("i18n_bm_profile", "Tarikh lahir" in page.inner_text("[data-testid=profile-form]"))
    page.click("[data-testid=open-quiz]"); page.wait_for_selector("[data-testid=quiz]")
    ck("i18n_bm_quiz", "Langkau semua" in page.inner_text("[data-testid=quiz]"))
    page.keyboard.press("Escape"); page.wait_for_selector("[data-testid=quiz]", state="detached")
    page.click("button[aria-pressed]:text-is('EN'):visible")
    ctx.close()

    # --- viewport sweep (login pakai token)
    for w, h in [(360, 740), (768, 1024), (1280, 800)]:
        c2 = b.new_context(viewport={"width": w, "height": h}); pg = c2.new_page()
        pg.on("response", lambda r: R.setdefault("resp_ge400", []).append([r.status, r.url]) if r.status>=400 else None)
        pg.on("console", lambda m: R["console_errors"].append(m.text+" @"+m.location.get("url","")[:70]) if m.type == "error" else None)
        pg.on("pageerror", lambda e: R["console_errors"].append("pageerror: " + str(e)))
        pg.add_init_script(f"localStorage.setItem('studex-token','{token}')")
        pg.goto(FRONT + "/settings"); pg.wait_for_selector("[data-testid=profile-form]"); pg.wait_for_timeout(600)
        hs = pg.evaluate("[document.documentElement.scrollWidth - innerWidth, Math.max(...Array.from(document.querySelectorAll('main, .v2-shell, body')).map(e=>e.scrollWidth-e.clientWidth))]")
        R["hscroll"][f"settings-{w}"] = max(hs)
        R["hit_under_44"][f"settings-{w}"] = pg.evaluate(MEASURE)
        pg.screenshot(path=f"{SH}/{w}-settings.png", full_page=True)
        pg.evaluate("document.querySelector('[data-testid=open-quiz]').click()"); pg.wait_for_selector("[data-testid=quiz]")
        pg.wait_for_timeout(300)
        hs = pg.evaluate("document.documentElement.scrollWidth - innerWidth")
        R["hscroll"][f"quiz-{w}"] = max(hs, 0)
        qs = pg.evaluate("(() => { const r=document.querySelector('[data-testid=quiz] [role=dialog]').getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right), Math.round(r.bottom), innerWidth, innerHeight] })()")
        ck(f"quiz_within_viewport_{w}", qs[0] >= 0 and qs[1] <= qs[3] and qs[2] <= qs[4], str(qs))
        R["hit_under_44"][f"quiz-{w}"] = pg.evaluate(MEASURE)
        pg.screenshot(path=f"{SH}/{w}-quiz.png")
        # step avatar utk ukur
        pg.click("[data-testid=quiz-skip]"); pg.wait_for_selector("[data-testid=quiz-q-avatar]")
        R["hit_under_44"][f"quiz-avatar-{w}"] = pg.evaluate(MEASURE)
        pg.screenshot(path=f"{SH}/{w}-quiz-avatar.png")
        pg.keyboard.press("Escape"); pg.wait_for_timeout(500)
        # mobile drawer sidebar kartu akun (360)
        c2.close()
    b.close()

R["hit_under_44_total"] = sum(len(v) for v in R["hit_under_44"].values())
R["hscroll_max"] = max(R["hscroll"].values())
R["console_error_count"] = len(R["console_errors"])
R["checks_failed"] = [k for k, v in R["checks"].items() if not v]
json.dump(R, open(ROOT + "/verify.json", "w"), indent=2)
print(json.dumps({k: R[k] for k in ["hit_under_44", "hscroll", "console_errors", "checks_failed", "resp_ge400", "reqfail", "server_413_status", "account_card_with_avatar", "account_card_bottom_gap_px"]}, indent=1))
