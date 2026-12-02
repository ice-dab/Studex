# RUN_ID=2241c320-c984-4a76-b131-1e50964fba31
"""W9F2 QA E2E final: sliding dot indicator + checklist §12 + screenshots.

Prasyarat (dijalankan manual sebelum script ini):
  - backend uvicorn port 8231 (DB sqlite scripts/tmp-w9f2-qa.db, CORS 3031)
  - frontend `next start` port 3031 (build NEXT_PUBLIC_API_BASE_URL=8231)
  - token scripts/tmp-w9f2-token.txt (seed: scripts/tmp-w9f2-seed.py)
Sertakan RUN_ID tiap file bukti. Output JSON di stdout.
"""
import json
import time

from playwright.sync_api import sync_playwright

FRONT = "http://localhost:3031"
OUT = {}

def rect(pg, sel):
    return pg.locator(sel).bounding_box()

def center(r):
    return r["y"] + r["height"] / 2

def aligned(pg, sel, dot_sel):
    d = rect(pg, dot_sel)
    t = rect(pg, sel)
    return abs(center(t) - center(d)) < 2

def run():
    tok = open("scripts/tmp-w9f2-token.txt").read().strip()
    with sync_playwright() as p:
        browser = p.chromium.launch()

        # ============ MOTION NORMAL ============
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        pg = ctx.new_page()
        pg.goto(f"{FRONT}/login")
        pg.evaluate("t => localStorage.setItem('studex-token', t)", tok)
        pg.goto(f"{FRONT}/dashboard")
        pg.wait_for_selector("h1:has-text('Welcome back')", timeout=15000)
        time.sleep(0.8)

        DOT = "aside [data-testid='nav-dot']"
        assert pg.locator(DOT).count() == 1
        r0 = rect(pg, DOT)
        OUT["dot_start_aligned_dashboard"] = aligned(pg, "aside [data-nav-key='dashboard']", DOT)
        assert OUT["dot_start_aligned_dashboard"]
        OUT["dot_transition_css"] = pg.evaluate(
            "getComputedStyle(document.querySelector(\"aside [data-testid='nav-dot']\")).transition")
        assert "transform" in OUT["dot_transition_css"] and ("250ms" in OUT["dot_transition_css"] or "0.25s" in OUT["dot_transition_css"]), OUT["dot_transition_css"]

        # --- SLIDING DOT TEST 1: Dashboard -> Rubric (view switch) ---
        pg.click("aside [data-nav-key='rubric']")
        mid = rect(pg, DOT)  # ambil saat animasi jalan (opsional)
        time.sleep(0.55)     # > 250ms transition
        r1 = rect(pg, DOT)
        OUT["dot_dy_rubric"] = round(r1["y"] - r0["y"], 1)
        assert abs(OUT["dot_dy_rubric"]) > 10, OUT["dot_dy_rubric"]
        OUT["dot_aligned_rubric"] = aligned(pg, "aside [data-nav-key='rubric']", DOT)
        assert OUT["dot_aligned_rubric"]

        # --- SLIDING DOT TEST 2: Rubric -> Literature (opsi dropdown Research) ---
        # literature = opsi dropdown tanpa href -> view internal; sidebar tetap mount.
        # dropdown default open di dashboard; pastikan terbuka.
        if not pg.locator("aside [data-nav-key='literature']").count():
            pg.click("aside [data-nav-key='research']")
            time.sleep(0.3)
        pg.click("aside [data-nav-key='literature']")
        time.sleep(0.55)
        r2 = rect(pg, DOT)
        OUT["dot_dy_literature"] = round(r2["y"] - r1["y"], 1)
        assert abs(OUT["dot_dy_literature"]) > 10, OUT["dot_dy_literature"]
        OUT["dot_aligned_literature_dropdown"] = aligned(pg, "aside [data-nav-key='literature']", DOT)
        assert OUT["dot_aligned_literature_dropdown"]
        OUT["dot_transition_mid_capture"] = round(mid["y"], 1)

        # --- SLIDING DOT TEST 3: kembali Dashboard ---
        pg.click("aside [data-nav-key='dashboard']")
        time.sleep(0.55)
        r3 = rect(pg, DOT)
        OUT["dot_dy_back_dashboard"] = round(r3["y"] - r2["y"], 1)
        OUT["dot_end_aligned_dashboard"] = aligned(pg, "aside [data-nav-key='dashboard']", DOT)
        assert OUT["dot_end_aligned_dashboard"]

        # --- checklist §12 ---
        # Research dropdown urutan persis
        opts = pg.eval_on_selector_all(
            "aside ul [data-nav-key]",
            "els => els.map(e => e.textContent.trim())")
        OUT["dropdown_options"] = opts
        assert opts == ["New research", "Literature search", "My library", "Workspace",
                        "Research assistant", "History"], opts
        # PDF Studio tidak ada, File converter ada
        OUT["no_pdf_studio"] = "PDF Studio" not in pg.content()
        assert OUT["no_pdf_studio"]
        OUT["has_file_converter"] = pg.locator("aside [data-nav-key='converter']").count() == 1
        assert OUT["has_file_converter"]
        # nav urutan 5 item
        OUT["nav_items"] = pg.eval_on_selector_all(
            "aside nav > div > [data-nav-key], aside nav [data-nav-key]",
            """els => {
              const keys = els.map(e => e.getAttribute('data-nav-key'));
              const top = keys.filter(k => ['dashboard','research','converter','rubric','settings'].includes(k));
              const unique = [...new Set(top)];
              return unique;
            }""")
        assert OUT["nav_items"] == ["dashboard", "research", "converter", "rubric", "settings"]
        # tidak ada strip statistik (h1 nested dalam section welcome per §5.4,
        # jadi `main h1 ~ section` tidak akan match — cek section welcome langsung)
        OUT["no_stat_strip"] = not pg.locator("main section").first.evaluate(
            "e => /statistic|papers checked|credibility index/i.test(e.textContent)")
        OUT["no_stat_words"] = not pg.evaluate(
            "/papers checked|average credibility|retraction caught/i.test(document.body.textContent)")
        assert OUT["no_stat_words"]
        # workspaces: user punya 1 ws seed -> 1 kartu, <= 3
        OUT["ws_cards"] = pg.locator("section:has(h2:text('Your workspaces')) ul > li").count()
        assert 0 <= OUT["ws_cards"] <= 3
        # kartu ws punya eyebrow type
        if OUT["ws_cards"]:
            card_txt = pg.locator("section:has(h2:text('Your workspaces')) ul > li").first.inner_text()
            OUT["ws_card_has_type"] = "Thesis" in card_txt or "Workspace" in card_txt
        # recent research: 5 rows (seed 6 project, sorted last_opened), tanpa View all
        rows = pg.locator("section:has(h2:text('Recent research')) ul > li")
        OUT["recent_rows"] = rows.count()
        assert 0 < OUT["recent_rows"] <= 5
        recent_txt = pg.locator("section:has(h2:text('Recent research'))").inner_text()
        assert "View all" not in recent_txt
        OUT["recent_no_viewall"] = True
        # kolom purpose & badge
        OUT["recent_has_purpose_col"] = "Purpose" in recent_txt
        OUT["recent_has_status_badge"] = pg.locator(
            "section:has(h2:text('Recent research')) [class*='rounded-[99px]']").count() >= 1
        # fonts (fontFamily berisi var token __inter_xxx — match u/fallback/serif)
        OUT["fonts"] = pg.evaluate("""async () => {
          await document.fonts.ready;
          const fam = sel => {
            const el = document.querySelector(sel);
            return el ? getComputedStyle(el).fontFamily.toLowerCase() : '';
          };
          const h1 = fam('h1'), mono = fam('p.font-mono'), ui = fam('header button');
          return {
            h1_serif: h1.includes('newsreader') || h1.includes('__newsreader') || /serif(?!.*sans)/.test(h1),
            eyebrow_mono: mono.includes('jetbrains') || mono.includes('__jetbrains') || mono.includes('monospace'),
            body_inter: ui.includes('inter') || ui.includes('__inter'),
          };
        }""")
        assert all(OUT["fonts"].values()), OUT["fonts"]
        # EN/BM toggle swap semua string §9
        pg.click("div[role='group'][aria-label='Language'] button:has-text('bm')")
        time.sleep(0.3)
        body_bm = pg.inner_text("body")
        OUT["bm_checks"] = {k: v in body_bm for k, v in {
            "Papan pemuka": "Papan pemuka",
            "Penyelidikan baharu": "Penyelidikan baharu",
            "Carian literatur": "Carian literatur",
            "Pustaka saya": "Pustaka saya",
            "Ruang kerja": "Ruang kerja",
            "Pembantu penyelidikan": "Pembantu penyelidikan",
            "Sejarah": "Sejarah",
            "Penukar fail": "Penukar fail",
            "Rubrik": "Rubrik",
            "Tetapan": "Tetapan",
            "Ruang kerja anda": "Ruang kerja anda",
            "Penyelidikan terkini": "Penyelidikan terkini",
            "Selamat kembali, Rani.": "Selamat kembali, Rani.",
            "Draf": "Draf",
        }.items()}
        OUT["bm_h1"] = pg.locator("h1").inner_text()
        OUT["html_lang"] = pg.evaluate("document.documentElement.lang")
        assert "Selamat kembali" in OUT["bm_h1"]
        assert OUT["html_lang"] == "ms"
        pg.click("div[role='group'][aria-label='Language'] button:has-text('en')")
        time.sleep(0.2)
        # tanpa shadow
        OUT["no_shadow"] = pg.evaluate("""() => {
          let bad = 0;
          document.querySelectorAll('main *, aside *').forEach(e => {
            if (getComputedStyle(e).boxShadow !== 'none') bad++;
          });
          return bad === 0;
        }""")
        assert OUT["no_shadow"]
        # sidebar sticky + account card
        OUT["sidebar_sticky"] = "sticky" in pg.evaluate(
            "() => getComputedStyle(document.querySelector('aside > div')).position")
        assert OUT["sidebar_sticky"]
        pg.mouse.wheel(0, 1200)
        time.sleep(0.3)
        acc = pg.locator("aside").inner_text()
        OUT["account_card_text"] = "Student · Free plan" in acc
        assert OUT["account_card_text"]
        OUT["account_card_visible_after_scroll"] = pg.evaluate(
            "() => { const c = [...document.querySelectorAll('aside > div > div > div')].pop();"
            " const r = c.getBoundingClientRect(); return r.y >= 0 && r.bottom <= innerHeight; }")
        pg.mouse.wheel(0, -1200)
        # sidebar width 248
        OUT["sidebar_width"] = rect(pg, "aside")["width"]
        assert abs(OUT["sidebar_width"] - 248) < 1, OUT["sidebar_width"]
        # focus ring: tab ke elemen nav
        pg.keyboard.press("Tab")  # skip link
        pg.keyboard.press("Tab")
        OUT["focus_visible"] = pg.evaluate("""() => {
          const a = document.activeElement;
          const cs = getComputedStyle(a);
          return cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) >= 2;
        }""")

        # --- file converter route berfungsi (nav keluar dashboard) ---
        with pg.expect_navigation():
            pg.click("aside [data-nav-key='converter']")
        OUT["converter_route"] = pg.url
        pg.goto(f"{FRONT}/dashboard")
        pg.wait_for_selector("h1:has-text('Welcome back')")
        # tunggu scroll-reveal selesai (transisi 0.3s) agar screenshot tidak menangkap
        # konten di tengah fade-in (tampak "pudar" di full-page capture)
        pg.wait_for_function(
            "() => [...document.querySelectorAll('.w9-reveal')].every(e => getComputedStyle(e).opacity === '1')",
            timeout=5000)
        time.sleep(0.2)

        pg.screenshot(path="shots/w9f2-1280.png", full_page=True)

        # ---- 768 (tablet: drawer + 2 kartu) ----
        pg.set_viewport_size({"width": 768, "height": 1024})
        time.sleep(0.5)
        OUT["ws_cards_768"] = pg.locator(
            "section:has(h2:text('Your workspaces')) ul > li").count()
        OUT["sidebar_hidden_768"] = pg.locator("aside").count() == 0 or pg.evaluate(
            "() => getComputedStyle(document.querySelector('aside')).display === 'none'")
        pg.screenshot(path="shots/w9f2-768.png", full_page=True)

        # ---- 390 (phone) ----
        pg.set_viewport_size({"width": 390, "height": 844})
        time.sleep(0.5)
        pg.screenshot(path="shots/w9f2-390.png", full_page=True)
        # drawer: dot perilaku sama
        pg.click("button[aria-label='Open menu']")
        time.sleep(0.4)
        DDOT = "div[role='dialog'] [data-testid='nav-dot']"
        OUT["drawer_dot_exists"] = pg.locator(DDOT).count() == 1
        assert OUT["drawer_dot_exists"]
        OUT["drawer_dot_aligned_dashboard"] = aligned(pg, "div[role='dialog'] [data-nav-key='dashboard']", DDOT)
        assert OUT["drawer_dot_aligned_dashboard"]
        dr0 = rect(pg, DDOT)
        pg.click("div[role='dialog'] [data-nav-key='rubric']")
        time.sleep(0.3)
        pg.click("button[aria-label='Open menu']")
        time.sleep(0.4)
        dr1 = rect(pg, DDOT)
        OUT["drawer_dot_dy"] = round(dr1["y"] - dr0["y"], 1)
        assert abs(OUT["drawer_dot_dy"]) > 10, OUT["drawer_dot_dy"]
        OUT["drawer_dot_aligned_rubric"] = aligned(pg, "div[role='dialog'] [data-nav-key='rubric']", DDOT)
        assert OUT["drawer_dot_aligned_rubric"]
        pg.screenshot(path="shots/w9f2-390-drawer.png")
        ctx.close()

        # ============ REDUCED MOTION ============
        ctx2 = browser.new_context(viewport={"width": 1280, "height": 900},
                                   reduced_motion="reduce")
        pg2 = ctx2.new_page()
        pg2.goto(f"{FRONT}/login")
        pg2.evaluate("t => localStorage.setItem('studex-token', t)", tok)
        pg2.goto(f"{FRONT}/dashboard")
        pg2.wait_for_selector("h1:has-text('Welcome back')", timeout=15000)
        time.sleep(0.5)
        OUT["rm_dot_transition"] = pg2.evaluate(
            "getComputedStyle(document.querySelector(\"aside [data-testid='nav-dot']\")).transition")
        assert OUT["rm_dot_transition"] == "none", OUT["rm_dot_transition"]
        OUT["rm_skeleton_animation"] = "none" in pg2.evaluate(
            "() => { const s = document.querySelector('.w9-skeleton');"
            " return s ? getComputedStyle(s).animationName : 'no-skeleton'; }")
        # skeleton muncul saat loading — di reduced-motion state reveal langsung visible
        OUT["rm_reveal_visible"] = pg2.evaluate(
            "() => { const s = document.querySelector('.w9-reveal');"
            " return s ? getComputedStyle(s).opacity === '1' : 'no-reveal'; }")
        pg2.screenshot(path="shots/w9f2-1280-reduced.png", full_page=True)
        ctx2.close()
        browser.close()

    print("RESULT_JSON:", json.dumps(OUT, indent=1, ensure_ascii=False))
    print("ALL_PASS")

if __name__ == "__main__":
    try:
        run()
    except BaseException:
        import traceback
        traceback.print_exc()
        print("PARTIAL_JSON:", json.dumps(OUT, indent=1, ensure_ascii=False))
        raise
