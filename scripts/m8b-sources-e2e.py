# RUN_ID=9589b4c6-60c1-40c2-864c-ef520504cf37
"""M8b e2e (Playwright, API mock): 390/768/1440.
Uji: (1) toggle sidebar app + sidebar project; (2) /workspace/[id] = chat General
lebar penuh TANPA kolom kanan; (3) pop-up Sources: buka/tutup/Esc/fokus trap;
(4) hscroll 0; (5) console error 0.
Pakai: BASE=http://localhost:3457 API=http://localhost:8241 /usr/local/bin/python3 scripts/m8b-sources-e2e.py
Exit 1 bila ada gagal. Screenshot: ~/workspace/p0/evidence/m8b-*.png"""
import json, os, re, sys
from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE", "http://localhost:3457")
API = os.environ.get("API", "http://localhost:8241")
OUT = os.path.expanduser("~/workspace/p0/evidence"); os.makedirs(OUT, exist_ok=True)
WIDTHS = [(390, 844), (768, 1024), (1440, 900)]

DASH = {"user": {"name": "Rani Kusuma", "email": "r@x.io"},
        "workspaces": [{"id": "w1", "name": "Thesis AI", "type": "Thesis", "project_count": 2}],
        "recent_projects": []}
WS = {"id": "w1", "name": "Thesis AI", "type": "research_paper", "description": None,
      "citation_style": None, "output_language": None, "level": None, "field_of_study": None}
PROJECTS = {"projects": [
    {"id": "p1", "name": "BAB 1", "created_at": "2026-12-01", "document_count": 2, "ask_session_count": 1},
]}
P1 = {"project": {"id": "p1", "name": "BAB 1", "created_at": "2026-12-01", "document_count": 2, "ask_session_count": 1},
      "documents": [
    {"id": "d1", "name": "rubric.pdf", "kind": "pdf", "size_bytes": 10240, "source": "upload", "paper_id": None, "created_at": "2026-12-01"},
    {"id": "d2", "name": "Paper A: AI in education", "kind": "pdf", "size_bytes": 20480, "source": "search_saved", "paper_id": "pa", "created_at": "2026-12-02"},
]}
# Kontrak M8b-BE (RUN_ID=6f9b461d): GET /sources, /sources/prisma, POST summarize
SOURCES = {"scope": {"workspace_id": "w1", "project_id": None}, "sources": [
    {"id": "s1", "origin": "manual", "title": "Paper A: AI in education effects",
     "authors": ["Gema Lusztig", "Ada Lovelace"], "year": 2021, "doi": "10.1/x", "source_url": None,
     "journal": "J. Learn. Sci.", "abstract": "AI education applications.",
     "credibility": 72, "tier": "Medium", "citation_count": 42, "relevance": 85,
     "citations": {"apa": "Lusztig, G. (2021). Paper A. J. Learn. Sci.", "mla": "Lusztig, G. Paper A.",
                   "ieee": "G. Lusztig, Paper A.", "bibtex": "@article{lusztig2021paper}"},
     "score_explain": {"score": 72, "reasons": ["metadata complete"]}},
    {"id": "s2", "origin": "manual", "title": "Paper B: Comments on my papers",
     "authors": ["Yustinus Mali"], "year": 2017, "doi": None, "source_url": None,
     "journal": None, "abstract": None, "credibility": 30, "tier": "Low", "citation_count": 1,
     "relevance": 12, "citations": {"apa": "Mali (2017). Paper B.", "mla": "Mali, Paper B.",
                                    "ieee": "Y. Mali, Paper B.", "bibtex": "@article{mali2017paper}"},
     "score_explain": {"score": 30, "reasons": ["metadata missing"]}},
]}
PRISMA = {"scope": {"workspace_id": "w1", "project_id": None}, "stages": [
    {"stage": "identified", "count": 2, "exclude_reasons": []},
    {"stage": "screened", "count": 1, "exclude_reasons": []},
    {"stage": "included", "count": 1, "exclude_reasons": []},
    {"stage": "excluded", "count": 1, "exclude_reasons": ["credibility 30 < 75 (tier Low)"]},
], "per_source": {"manual": 2}, "counts": {"total": 2}}
SUMMARY = {"source_id": "s1", "mode": "extractive", "cached": False, "degraded_reason": None,
           "summary": {"objective": "Evaluate AI tutoring effects.", "method": "Systematic review.",
                       "findings": "15% improvement.", "limitations": "Not stated."}, "key_data": []}
PAPER_AI = {"paper_file_id": "s1", "title": "Paper A", "summary": {"objective": "O", "method": "M", "findings": "F", "limitations": "L"},
            "relevance": {"score": 85, "reason": ""}, "key_data": [], "mode": "ilmu", "cached": False, "disclaimer": ""}  # tidak dipakai (kontrak M8b: /sources/{sid}/summarize)
SESSIONS = {"sessions": [{"id": "gs", "title": "General", "position": 1, "created_at": "2026-12-01", "result_count": 0}]}
FILETYPES = {"research_ask": ["pdf", "docx", "txt"], "max_mb": 25, "targets": {}}

def mock(route):
    p = route.request.url.replace(API, "").split("?")[0]
    def ok(b): route.fulfill(status=200, content_type="application/json", headers={"access-control-allow-origin": "*", "access-control-allow-headers": "*"}, body=json.dumps(b))
    if route.request.method == "OPTIONS": return ok({})
    if p == "/api/me/onboarding": return ok({"done": True})
    if p == "/api/dashboard": return ok(DASH)
    if p == "/api/workspaces": return ok({"workspaces": [WS]})
    if p == "/api/workspaces/w1": return ok(WS)
    if p == "/api/workspaces/w1/open": return ok(WS)
    if p == "/api/workspaces/w1/projects": return ok(PROJECTS)
    if p == "/api/workspaces/w1/projects/p1": return ok(P1)
    if p == "/api/workspaces/w1/sources": return ok(SOURCES)
    if p == "/api/workspaces/w1/sources/prisma": return ok(PRISMA)
    if p == "/api/workspaces/w1/sources/s1/summarize": return ok(SUMMARY)
    if p == "/api/workspaces/w1/ask/sessions": return ok(SESSIONS)
    if p == "/api/filetypes": return ok(FILETYPES)
    if p == "/api/profile": return ok({"user_id": "u1", "field": "", "department": "", "research_topic": "", "level": "", "study_year": "", "preferred_language": "en", "extra_answers": None})
    return ok({"items": [], "total": 0, "page": 1, "size": 20, "pages": 0, "workspaces": [], "projects": [], "files": [], "sessions": [], "results": []})

def hscroll(page):
    return page.evaluate("() => { const d = document.scrollingElement; return d.scrollWidth - d.clientWidth; }")

def main():
    bad = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for w, h in WIDTHS:
            ctx = b.new_context(viewport={"width": w, "height": h})
            ctx.add_init_script("localStorage.setItem('studex-token','tok')")
            ctx.route(re.compile(re.escape(API) + r"/.*"), mock)
            pg = ctx.new_page()
            errors = []
            pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            pg.on("pageerror", lambda e: errors.append(str(e)))

            # --- 1. /workspace/w1 = chat General, lebar penuh, tanpa kolom kanan ---
            pg.goto(BASE + "/workspace/w1", wait_until="load"); pg.wait_for_timeout(2500)
            tag = "ws-chat"
            has_chat = pg.locator("[data-testid=chat-sources-btn]").count() > 0
            no_right_col = pg.locator("#pj-panel").count() == 0
            hs = hscroll(pg)
            print(f"[{w}] ws-chat: sources-btn={has_chat} no-right-col={no_right_col} hscroll={hs}")
            if not has_chat: bad.append((w, tag, "tombol Sources tidak ada"))
            if not no_right_col: bad.append((w, tag, "kolom kanan pj-panel masih ada"))
            if hs > 0: bad.append((w, tag, f"hscroll {hs}px"))
            pg.screenshot(path=f"{OUT}/m8b-wschat-{w}.png")

            # --- 2. pop-up Sources: buka, tab Sources, tier label, tutup via Esc ---
            pg.click("[data-testid=chat-sources-btn]"); pg.wait_for_timeout(500)
            dlg = pg.locator("[data-testid=sources-dialog]")
            if dlg.count() == 0:
                bad.append((w, tag, "dialog Sources tidak terbuka"))
            else:
                focus_in = pg.evaluate("() => document.activeElement.closest('[data-testid=sources-dialog]') !== null")
                if not focus_in: bad.append((w, tag, "fokus awal tidak di dalam dialog"))
                # tab Sources
                pg.click("#src-tab-src"); pg.wait_for_timeout(700)
                n_cards = pg.locator("[data-testid=sources-list] li").count()
                if n_cards != 2: bad.append((w, tag, f"kartu sources {n_cards} != 2"))
                pill = pg.locator("[data-testid=source-scores]").first.inner_text()
                # tier kredibilitas dari SERVER (kontrak M8b: 72 (Medium)), relevansi tier lokal
                if "85 (HIGH)" not in pill or "72 (MEDIUM)" not in pill or "CITATIONS: 42" not in pill:
                    bad.append((w, tag, f"tier pill salah: {pill!r}"))
                pg.screenshot(path=f"{OUT}/m8b-sources-tab-{w}.png")
                # fokus trap: Tab x30 tetap dalam dialog
                for _ in range(30): pg.keyboard.press("Tab")
                focus_in = pg.evaluate("() => document.activeElement.closest('[data-testid=sources-dialog]') !== null")
                if not focus_in: bad.append((w, tag, "fokus lolos dari dialog (trap gagal)"))
                # Summarize
                pg.locator("[data-testid=sources-list] li").first.get_by_role("button", name=re.compile("Summarize|Ringkaskan")).click()
                pg.wait_for_timeout(600)
                if "Evaluate AI tutoring" not in pg.locator("[data-testid=sources-list] li").first.inner_text():
                    bad.append((w, tag, "summarize tidak menampilkan ringkasan kontrak M8b"))
                # Citation
                pg.locator("[data-testid=sources-list] li").first.get_by_role("button", name=re.compile("^Cite$|^Kutip$")).click()
                pg.wait_for_timeout(300)
                cite = pg.locator("output").first.inner_text()
                if "Lusztig" not in cite: bad.append((w, tag, f"citation APA salah: {cite[:80]!r}"))
                pg.screenshot(path=f"{OUT}/m8b-cite-{w}.png")
                # tutup via Esc
                pg.keyboard.press("Escape"); pg.wait_for_timeout(400)
                if pg.locator("[data-testid=sources-dialog]").count() > 0:
                    bad.append((w, tag, "Esc tidak menutup dialog"))
            # overlay tutup (buka lagi lalu klik overlay)
            if w >= 768:
                pg.click("[data-testid=chat-sources-btn]"); pg.wait_for_timeout(400)
                pg.mouse.click(w // 2 if w == 390 else 30, 20)  # klik overlay area kiri-atas
                pg.wait_for_timeout(300)
                # area kiri-atas pada desktop = overlay mungkin; verifikasi via klik koordinat jauh dari dialog
                pg.keyboard.press("Escape")

            # --- 3. toggle sidebar project (>=768) ---
            if w >= 768:
                tog = pg.locator("[data-testid=pj-sidebar-toggle]")
                if tog.count() == 0:
                    bad.append((w, "sidebar", "tombol collapse sidebar project tidak ada"))
                else:
                    w_before = pg.locator("main#v2-main").bounding_box()["width"]
                    tog.first.click(); pg.wait_for_timeout(350)
                    w_after = pg.locator("main#v2-main").bounding_box()["width"]
                    if not (w_after > w_before): bad.append((w, "sidebar", f"chat tidak melebar: {w_before}->{w_after}"))
                    exp = pg.locator("[data-testid=pj-sidebar-expand]")
                    if exp.count() == 0: bad.append((w, "sidebar", "tombol expand tidak ada setelah collapse"))
                    else:
                        # state localStorage tersimpan
                        ls = pg.evaluate("() => localStorage.getItem('studex-sidebar-project')")
                        if ls != "0": bad.append((w, "sidebar", f"localStorage project = {ls!r} != '0'"))
                        exp.first.click(); pg.wait_for_timeout(350)
                        ls = pg.evaluate("() => localStorage.getItem('studex-sidebar-project')")
                        if ls != "1": bad.append((w, "sidebar", f"localStorage project = {ls!r} != '1'"))
                    pg.screenshot(path=f"{OUT}/m8b-pjsidebar-open-{w}.png")
            else:
                # 390: sidebar default tertutup, buka = drawer overlay
                if pg.locator("[data-testid=pj-sidebar]").count() > 0:
                    bad.append((w, "sidebar", "sidebar project tampil inline di 390 (harus drawer)"))

            # --- 4. halaman project: sidebar toggle + lebar penuh ---
            pg.goto(BASE + "/workspace/w1/project/p1", wait_until="load"); pg.wait_for_timeout(2000)
            tag = "pj-chat"
            no_right_col = pg.locator("#pj-panel").count() == 0
            has_chat = pg.locator("[data-testid=chat-sources-btn]").count() > 0
            hs = hscroll(pg)
            print(f"[{w}] pj-chat: no-right-col={no_right_col} sources-btn={has_chat} hscroll={hs}")
            if not no_right_col: bad.append((w, tag, "kolom kanan masih ada di project"))
            if not has_chat: bad.append((w, tag, "tombol Sources tidak ada di project"))
            if hs > 0: bad.append((w, tag, f"hscroll {hs}px"))
            pg.screenshot(path=f"{OUT}/m8b-pjchat-{w}.png")
            # pop-up di project: buka/tutup
            pg.click("[data-testid=chat-sources-btn]"); pg.wait_for_timeout(400)
            if pg.locator("[data-testid=sources-dialog]").count() == 0:
                bad.append((w, tag, "dialog Sources tidak terbuka di project"))
            pg.keyboard.press("Escape"); pg.wait_for_timeout(300)

            # --- 5. halaman /dashboard: toggle sidebar app ---
            pg.goto(BASE + "/dashboard", wait_until="load"); pg.wait_for_timeout(2000)
            tag = "app-sidebar"
            if w >= 900:
                tog = pg.locator("[data-testid=app-sidebar-toggle]")
                if tog.count() == 0:
                    bad.append((w, tag, "tombol collapse sidebar app tidak ada"))
                else:
                    main_sel = "main#w9-main"
                    w_before = pg.locator(main_sel).bounding_box()["width"]
                    tog.first.click(); pg.wait_for_timeout(350)
                    w_after = pg.locator(main_sel).bounding_box()["width"]
                    if not (w_after > w_before): bad.append((w, tag, f"main tidak melebar: {w_before}->{w_after}"))
                    if pg.locator("[data-testid=app-sidebar-expand]").count() == 0:
                        bad.append((w, tag, "tombol expand sidebar app tidak ada"))
                    ls = pg.evaluate("() => localStorage.getItem('studex-sidebar-app')")
                    if ls != "0": bad.append((w, tag, f"localStorage app = {ls!r}"))
                    pg.screenshot(path=f"{OUT}/m8b-appsidebar-collapsed-{w}.png")
                    pg.locator("[data-testid=app-sidebar-expand]").first.click(); pg.wait_for_timeout(350)
            else:
                # <900px: sidebar inline HANYA bila terlihat (elemen hidden-by-CSS
                # tetap di DOM; cek offsetParent, bukan count).
                vis = pg.locator("[data-testid=app-sidebar-collapsed], [data-testid=app-sidebar-toggle]").evaluate_all(
                    "els => els.some(e => e.offsetParent !== null)")
                if vis:
                    bad.append((w, tag, "sidebar app tampil inline di <900px"))
            hs = hscroll(pg)
            if hs > 0: bad.append((w, tag, f"hscroll dashboard {hs}px"))
            pg.screenshot(path=f"{OUT}/m8b-dashboard-{w}.png")

            errs = [e for e in errors if "favicon" not in e and "404" not in e and "net::ERR_FAILED" not in e and "Failed to load resource" not in e]
            if errs:
                bad.append((w, "console", f"{len(errs)} error: {errs[:3]}"))
            print(f"[{w}] console errors: {len(errs)}")
            ctx.close()
        b.close()
    print()
    for b_ in bad: print("FAIL:", b_)
    print(f"\n{len(bad)} gagal")
    sys.exit(1 if bad else 0)

main()
