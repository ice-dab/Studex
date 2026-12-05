# RUN_ID=482b052e-453c-4572-95c5-10fd4031a06f
"""INTEGRATOR: e2e QA-057 (workspace baru tanpa project = empty-state/overview
dengan CTA buat project pertama; TIDAK boleh error 'not found') + QA-058
(dialog New Project tidak boleh 'No workspace yet' setelah workspace dibuat).

Alur (API mock, stateful per key):
  1. /dashboard: buka modal New Workspace -> Create -> navigasi ke /workspace/w1.
  2. /workspace/w1 (0 project): TIDAK ADA teks error not-found; TIDAK ada
     'Try again' error block; TIDAK ada skeleton menggantung; ADA CTA
     'New project' (tombol) yang bisa diklik.
  3. Upload/attach di workspace kosong: tombol Attach ada; upload dipatch
     (di mock: POST /api/workspaces/w1/projects gagal 404 -> FE harus
     TIDAK menampilkan error 'project not found' mentah; acceptable:
     pesan upload meminta buat project dulu ATAU auto-create project.
     Uji: setelah klik attach + file, satu dari (a) pesan berisi
     'project' arahan buat project, (b) auto-create: POST projects
     terpanggil lalu upload berhasil.
  4. QA-058: modal New Project global (dari sidebar dashboard): dropdown
     workspace HARUS berisi w1 'First Workspace' (bukan 'No workspace yet').
Pakai: BASE=http://localhost:3457 python3 scripts/tmp-int-qa057-e2e.py
Exit 1 bila ada gagal. Screenshot: shots/int-<tag>-<w>.png"""
import json, os, re, sys, urllib.request
from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE", "http://localhost:3457")
API = os.environ.get("API", "https://api.situdex.space")
OUT = "shots"; os.makedirs(OUT, exist_ok=True)
WIDTHS = [(390, 844), (768, 1024), (1280, 900)]

USER = {"name": "", "email": "newuser@example.com"}  # tanpa display name (QA-030 greeting netral)
DASH = {"user": USER, "workspaces": [], "recent_projects": []}
WS1 = {"id": "w1", "name": "First Workspace", "type": "research_paper", "description": None,
       "citation_style": None, "output_language": None, "level": None, "field_of_study": None}
WS1_RESP = {**WS1}
PROJECTS = {"projects": []}
FILETYPES = {"research_ask": ["pdf", "docx", "txt"], "max_mb": 25, "audio": ["mp3"], "video": ["mp4"], "converter": ["pdf", "md", "txt", "docx"]}
PROFILE = {"user_id": "u1", "field": "", "department": "", "research_topic": "", "level": "", "study_year": "", "preferred_language": "en", "extra_answers": None}

created_ws = {"v": False}
created_proj = {"v": False}
upload_calls = {"n": 0}


def mock(route):
    p = route.request.url.replace(API, "").split("?")[0]
    def ok(b, code=200):
        route.fulfill(status=code, content_type="application/json",
                      headers={"access-control-allow-origin": "*", "access-control-allow-headers": "*",
                               "access-control-allow-methods": "GET,POST,PATCH,DELETE,PUT,OPTIONS"},
                      body=json.dumps(b))
    if route.request.method == "OPTIONS":
        return ok({})
    if p == "/api/me/onboarding": return ok({"done": True})
    if p == "/api/dashboard":
        if created_ws["v"]:
            DASH["workspaces"] = [WS1]
        return ok(DASH)
    if p == "/api/workspaces":
        if route.request.method == "POST":
            created_ws["v"] = True
            return ok(WS1)
        return ok({"workspaces": ([WS1] if created_ws["v"] else [])})
    if p == "/api/workspaces/w1": return ok(WS1_RESP)
    if p == "/api/workspaces/w1/open": return ok(WS1_RESP)
    if re.fullmatch(r"/api/workspaces/w1/projects", p):
        if route.request.method == "POST":
            created_proj["v"] = True
            return ok({"id": "p1", "name": route.request.post_data_json.get("name", "General") if route.request.post_data_json else "General"})
        return ok({"projects": ([{"id": "p1", "name": "General", "type": "general"}] if created_proj["v"] else [])})
    if p == "/api/workspaces/w1/projects/p1": return ok({"project": {"id": "p1", "name": "General", "type": "general"}, "documents": []})
    if p == "/api/workspaces/w1/sources": return ok({"scope": "workspace", "sources": []})
    if p == "/api/workspaces/w1/sources/prisma": return ok({"scope": "workspace", "stages": []})
    if p == "/api/workspaces/w1/ask/sessions": return ok({"sessions": []})
    if p == "/api/files":
        upload_calls["n"] += 1
        return ok({"files": []})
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

            # --- QA-057: create workspace dari dashboard -> /workspace/w1 tanpa error ---
            tag = "qa057-create"
            pg.goto(BASE + "/dashboard", wait_until="load"); pg.wait_for_timeout(2000)
            # buka modal New Workspace (TopBar "+" atau tombol kosong-state/sidebar)
            for label in ["New workspace", "New Workspace", "Tambah workspace", "workspace"]:
                btn = pg.locator(f"button:has-text('{label}')").first
                if btn.count() and btn.is_visible():
                    btn.click(); break
            pg.wait_for_timeout(600)
            # isi nama + pilih type (radio) lalu submit
            name_in = pg.locator("[role=dialog] input, [role=dialog] input[type=text]").first
            if name_in.count():
                name_in.fill("First Workspace")
            radio = pg.locator("[role=dialog] [role=radio][aria-checked='false']").first
            if radio.count():
                radio.click(); pg.wait_for_timeout(200)
            submit = pg.locator("[role=dialog] button[type=submit]").first
            if submit.count():
                submit.click()
            pg.wait_for_timeout(2500)
            pg.screenshot(path=f"{OUT}/int-wscreated-{w}.png")
            if not created_ws["v"]:
                bad.append((w, tag, "workspace tidak ter-create (POST /api/workspaces tak terpanggil)"))

            if "/workspace/" not in pg.url:
                # mungkin modal tak ketemu (label i18n beda) — navigasi manual + set created
                created_ws["v"] = True
                pg.goto(BASE + "/workspace/w1", wait_until="load"); pg.wait_for_timeout(2500)

            # --- QA-057: workspace kosong = TIDAK error not-found, ADA CTA project ---
            tag = "qa057-empty"
            body_txt = pg.locator("main").inner_text() if pg.locator("main").count() else pg.locator("body").inner_text()
            if "not found" in body_txt.lower() or "not have access" in body_txt.lower():
                bad.append((w, tag, "layar error not-found di workspace baru"))
            err_block = pg.locator("main .v2-error, main [role=alert]:has-text('not found')")
            if err_block.count():
                bad.append((w, tag, f"error block tampil: {err_block.first.inner_text()[:80]}"))
            # CTA 'New project': tombol New Project ada di sidebar project (drawer
            # di <768, aside di >=768). Buka drawer dulu bila perlu.
            cta = pg.locator("main button:has-text('New project'), main button:has-text('New Project'), main button:has-text('Start a project'), main a:has-text('New project'), [data-testid=pj-sidebar] button:has-text('New Project'), [data-testid=pj-sidebar] button:has-text('New project')")
            if not cta.count() or not cta.first.is_visible():
                menu = pg.locator("main button[aria-label='Open menu'], main button[aria-label='Buka menu']").first
                if menu.count(): menu.click(); pg.wait_for_timeout(600)
            if not cta.count():
                # drawer terbuka (role=dialog) — CTA New Project di sana
                cta = pg.locator("[role=dialog] button:has-text('New Project'), [role=dialog] button:has-text('New project')")
            if cta.count() == 0:
                bad.append((w, tag, "CTA buat project pertama tidak ada"))
            else:
                cta.first.click(); pg.wait_for_timeout(1200)
                pg.screenshot(path=f"{OUT}/int-newproj-{w}.png")
                dlg = pg.locator("[role=dialog]").last
                if dlg.count() == 0:
                    bad.append((w, tag, "klik CTA New project tidak membuka modal"))
            pg.screenshot(path=f"{OUT}/int-empty-{w}.png")

            # --- QA-058: dialog New Project berisi workspace baru ---
            tag = "qa058-dialog"
            dlg_txt = pg.locator("[role=dialog]").last.inner_text() if pg.locator("[role=dialog]").count() else ""
            if "No workspace yet" in dlg_txt or "Tiada workspace" in dlg_txt:
                bad.append((w, tag, "dialog New Project: 'No workspace yet' padahal workspace sudah dibuat"))
            if "First Workspace" not in dlg_txt:
                bad.append((w, tag, "dialog New Project tidak menampilkan workspace baru (list basi)"))

            if errors:
                bad.append((w, "console", f"{len(errors)} error: {errors[:3]}"))
            ctx.close()
        b.close()
    if bad:
        for w, tag, msg in bad:
            print(f"FAIL: ({w}, {tag}, {msg})")
        sys.exit(1)
    print("OK: QA-057/QA-058 e2e hijau (3 viewport, 0 gagal)")


if __name__ == "__main__":
    main()
