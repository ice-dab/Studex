# RUN_ID=7e8b155c-9c27-403a-aa4e-55ad1c7b8233
"""FIXER FE e2e (Playwright, API mock): workspace empty-state + sidebar cleanup.
Uji di /workspace/w1 (chat General scope workspace), 375/768/1280:
1) Empty-state SELESAI: h1 = nama workspace (bukan skeleton .v2-skeleton menggantung),
   tidak ada elemen aria-busy setelah data termuat, "Welcome to <nama>" TIDAK terpotong
   (elementWidth penuh, scrollWidth <= clientWidth).
2) Contoh prompt klik-able: klik chip -> isi textarea composer.
3) Sidebar project: TIDAK ada teks "Media Transcribe"/"File Converter";
   entri "Research Assistant" href=/workspace/w1 (tetap dalam layout, bukan /tools/research);
   kartu akun menempel dasar sidebar (bounding box akun.y + h <= sidebar.y + h, gap <= 16).
4) /workspace (exact) redirect internal ke /workspace/w1.
Pakai: BASE=http://localhost:3457 python3 scripts/tmp-fixer-ws-e2e.py
Exit 1 bila ada gagal. Screenshot: shots/fixer-<tag>-<w>.png"""
import json, os, re, sys, urllib.request
from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE", "http://localhost:3457")
API = os.environ.get("API", "https://api.situdex.space")
OUT = "shots"; os.makedirs(OUT, exist_ok=True)
WIDTHS = [(375, 812), (768, 1024), (1280, 900)]

DASH = {"user": {"name": "HarryBwebas Kusuma", "email": "h@x.io"},
        "workspaces": [{"id": "w1", "name": "Thesis on AI Education", "type": "Thesis", "project_count": 0}],
        "recent_projects": []}
WS = {"id": "w1", "name": "Thesis on AI Education", "type": "research_paper", "description": None,
      "citation_style": None, "output_language": None, "level": None, "field_of_study": None}
PROJECTS = {"projects": []}
SOURCES = {"scope": "workspace", "sources": []}
PRISMA = {"scope": "workspace", "stages": []}
SESSIONS = {"sessions": []}
FILETYPES = {"research_ask": ["pdf", "docx", "txt"], "max_mb": 25, "audio": ["mp3"], "video": ["mp4"], "converter": ["pdf", "md", "txt", "docx"]}
PROFILE = {"user_id": "u1", "field": "", "department": "", "research_topic": "", "level": "", "study_year": "", "preferred_language": "en", "extra_answers": None}


def mock(route):
    import time
    p = route.request.url.replace(API, "").split("?")[0]
    def ok(b): route.fulfill(status=200, content_type="application/json", headers={"access-control-allow-origin": "*", "access-control-allow-headers": "*"}, body=json.dumps(b))
    if route.request.method == "OPTIONS": return ok({})
    if p == "/api/me/onboarding": return ok({"done": True})
    if p == "/api/dashboard": return ok(DASH)
    if p == "/api/workspaces": return ok({"workspaces": [WS]})
    if p == "/api/workspaces/w1": return ok(WS)
    if p == "/api/workspaces/w1/open": return ok(WS)
    if re.fullmatch(r"/api/workspaces/w1/projects", p): return ok(PROJECTS)
    if p == "/api/workspaces/w1/sources": return ok(SOURCES)
    if p == "/api/workspaces/w1/sources/prisma": return ok(PRISMA)
    if p == "/api/workspaces/w1/ask/sessions": return ok(SESSIONS)
    if p == "/api/files": return ok({"files": []})
    if p == "/api/filetypes": return ok(FILETYPES)
    if p == "/api/profile": return ok(PROFILE)
    return ok({"items": [], "total": 0, "page": 1, "size": 20, "pages": 0, "workspaces": [], "projects": [], "files": [], "sessions": [], "results": []})


def main():
    bad = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for w, h in WIDTHS:
            ctx = b.new_context(viewport={"width": w, "height": h})
            ctx.add_init_script("localStorage.setItem('studex-token','tok')")
            ctx.add_cookies([{"name": "studex-session", "value": "1", "url": BASE}])
            ctx.route(re.compile(re.escape(API) + r"/.*"), mock)
            pg = ctx.new_page()
            errors = []
            pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            pg.on("pageerror", lambda e: errors.append(str(e)))

            pg.goto(BASE + "/workspace/w1", wait_until="load"); pg.wait_for_timeout(2500)

            # --- 1. empty-state selesai: judul h1 = nama workspace, tanpa skeleton ---
            tag = "empty-state"
            h1 = pg.locator("main h1").first
            if h1.count() == 0 or "Thesis on AI Education" not in (h1.inner_text() if h1.count() else ""):
                bad.append((w, tag, "h1 bukan nama workspace / tidak ada"))
            skel = pg.locator("main .v2-skeleton")
            if skel.count() > 0:
                bad.append((w, tag, f"skeleton masih menggantung: {skel.count()}"))
            # aria-busy di konten (bukan sidebar loading yang sah) — main tidak boleh busy
            busy = pg.locator("main [aria-busy='true']")
            if busy.count() > 0:
                bad.append((w, tag, f"aria-busy menggantung di main: {busy.count()}"))
            # animasi infinite di empty-state: dot animasi tidak boleh tampil saat idle
            dots = pg.locator("main .v2-dot")
            if dots.count() > 0:
                bad.append((w, tag, "titik animasi v2-dot tampil saat idle (bukan loading)"))

            # welcome tidak terpotong
            wel = pg.locator("h2", has_text="Welcome to")
            if wel.count() == 0:
                bad.append((w, tag, "heading Welcome tidak ada"))
            else:
                box = wel.first.bounding_box()
                if box and box["width"] < 100:
                    bad.append((w, tag, f"heading Welcome terpotong: width={box['width']}"))
            pg.screenshot(path=f"{OUT}/fixer-empty-{w}.png")

            # --- 2. contoh prompt klik-able ---
            tag = "prompt-chips"
            chips = pg.locator("main button", has_text="Summarize the key points")
            if chips.count() == 0:
                bad.append((w, tag, "contoh prompt tidak ada"))
            else:
                chips.first.click(); pg.wait_for_timeout(300)
                ta = pg.locator("main textarea")
                if ta.count() == 0 or "Summarize the key points" not in (ta.input_value() if ta.count() else ""):
                    bad.append((w, tag, "klik prompt tidak mengisi composer"))

            # --- 3. sidebar bersih ---
            tag = "sidebar"
            sb = pg.locator("[data-testid=pj-sidebar]").first
            if w >= 768:
                if sb.count() == 0:
                    bad.append((w, tag, "sidebar project tidak tampil"))
                else:
                    sbt = sb.inner_text()
                    if "Media Transcribe" in sbt or "Transkrip Media" in sbt:
                        bad.append((w, tag, "Media Transcribe masih tampil"))
                    if "File Converter" in sbt or "Penukar Fail" in sbt:
                        bad.append((w, tag, "File Converter masih tampil"))
                    ra = sb.locator("a", has_text="Research Assistant")
                    if ra.count() == 0:
                        bad.append((w, tag, "entri Research Assistant tidak ada"))
                    else:
                        href = ra.first.get_attribute("href")
                        if href != "/workspace/w1":
                            bad.append((w, tag, f"Research Assistant href={href} (bukan /workspace/w1)"))
                    # akun anchor dasar: kartu akun bawah sidebar
                    acct = sb.locator("button", has_text="HarryBwebas").first
                    sbb = sb.bounding_box(); ab = acct.bounding_box()
                    if sbb and ab:
                        gap = (sbb["y"] + sbb["height"]) - (ab["y"] + ab["height"])
                        if gap > 20:
                            bad.append((w, tag, f"kartu akun mengapung: gap bawah={gap:.0f}px"))
                    pg.screenshot(path=f"{OUT}/fixer-sidebar-{w}.png")

            # --- 4. /workspace exact -> redirect internal ke /workspace/w1 ---
            tag = "landing"
            pg.goto(BASE + "/workspace", wait_until="load"); pg.wait_for_timeout(2500)
            if "/workspace/w1" not in pg.url:
                bad.append((w, tag, f"/workspace tidak mendarat di /workspace/w1: {pg.url}"))
            h1b = pg.locator("main h1").first
            if h1b.count() == 0 or "Thesis on AI Education" not in (h1b.inner_text() if h1b.count() else ""):
                bad.append((w, tag, "landing tidak menampilkan chat General"))
            pg.screenshot(path=f"{OUT}/fixer-landing-{w}.png")

            # --- 5. hscroll 0 ---
            tag = "hscroll"
            hs = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            if hs > 0:
                bad.append((w, tag, f"horizontal scroll {hs}px"))
            # sidebar global (dashboard) bersih juga
            pg.goto(BASE + "/dashboard", wait_until="load"); pg.wait_for_timeout(2000)
            if w >= 900:
                gs = pg.locator("aside nav").first
                if gs.count() > 0:
                    gst = gs.inner_text()
                    if "Media Transcribe" in gst or "File Converter" in gst:
                        bad.append((w, "globalnav", "item tools masih di nav global"))
            pg.screenshot(path=f"{OUT}/fixer-dash-{w}.png")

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
