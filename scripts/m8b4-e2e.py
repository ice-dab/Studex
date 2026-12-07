# RUN_ID=82e1f1a6-4b26-49a4-b42f-326dc5891a23
"""M8b-4 e2e (Playwright, API mock): citation panel + thinking indicator.
Uji di /workspace/w1/project/p1 (390/768/1440):
1) Jawaban chat berisi fence ```json [citation]``` + baris "Note: ..." ->
   TIDAK ada string "```json" di DOM, kartu citation (data-testid=citation-panel
   + citation-card) muncul dengan page/snippet, teks jawaban bersih.
2) State loading: [data-testid=thinking-indicator] muncul dengan label teks.
Pakai: BASE=http://localhost:3457 /usr/local/bin/python3 scripts/m8b4-e2e.py
Exit 1 bila ada gagal. Screenshot: shots/m8b4-<tag>-<w>.png"""
import json, os, re, sys
from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE", "http://localhost:3457")
API = os.environ.get("API", "https://api.situdex.space")
OUT = "shots"; os.makedirs(OUT, exist_ok=True)
WIDTHS = [(390, 844), (768, 1024), (1280, 900)]

DASH = {"user": {"name": "Rani Kusuma", "email": "r@x.io"},
        "workspaces": [{"id": "w1", "name": "Thesis AI", "type": "Thesis", "project_count": 2}],
        "recent_projects": []}
WS = {"id": "w1", "name": "Thesis AI", "type": "research_paper", "description": None,
      "citation_style": None, "output_language": None, "level": None, "field_of_study": None}
PROJECTS = {"projects": [
    {"id": "p1", "name": "BAB 1: AI in education", "created_at": "2026-12-01", "document_count": 2, "ask_session_count": 1},
]}
P1 = {"project": {"id": "p1", "name": "BAB 1: AI in education", "created_at": "2026-12-01", "document_count": 2, "ask_session_count": 1},
      "documents": [
    {"id": "d1", "name": "rubric.pdf", "kind": "pdf", "size_bytes": 10240, "source": "upload", "paper_id": None, "created_at": "2026-12-01"},
]}
SESSIONS = {"sessions": [{"id": "gs", "title": "General", "position": 1, "created_at": "2026-12-01", "result_count": 0}]}
FILETYPES = {"research_ask": ["pdf", "docx", "txt"], "max_mb": 25, "audio": ["mp3", "wav", "m4a"], "video": ["mp4"], "converter": ["pdf", "md", "txt", "docx"]}

# M8b-4: jawaban mock — fence json + Note line (blok mentah yang bocor dari backend)
ANSWER_RAW = (
    "The paper uses a mixed-methods design.\n"
    "Note: The segment on page 1 does not contain sample size.\n"
    "```json\n"
    "[{\"page\": 1, \"snippet\": \"We surveyed 120 students across three schools.\", \"file_name\": \"methodology.pdf\"}, "
    "{\"page\": 3, \"snippet\": \"Interviews were semi-structured.\", \"file_name\": \"methodology.pdf\"}]\n"
    "```"
)
ASK_CITE = {"session_id": "s9", "answer": ANSWER_RAW, "mode": "general", "grounded": True,
            "degraded_reason": None, "citations": []}
ASK_PLAIN = {"session_id": "s9", "answer": "Jawaban umum.", "mode": "general", "grounded": False,
             "degraded_reason": None, "citations": []}


def mock(route):
    import time
    p = route.request.url.replace(API, "").split("?")[0]
    # delay agar indikator thinking sempat terlihat saat busy
    if re.fullmatch(r"/api/workspaces/w1/projects/p1/ask", p):
        time.sleep(1.2)
    def ok(b): route.fulfill(status=200, content_type="application/json", headers={"access-control-allow-origin": "*", "access-control-allow-headers": "*"}, body=json.dumps(b))
    if route.request.method == "OPTIONS": return ok({})
    if p == "/api/me/onboarding": return ok({"done": True})
    if p == "/api/dashboard": return ok(DASH)
    if p == "/api/workspaces": return ok({"workspaces": [WS]})
    if p == "/api/workspaces/w1": return ok(WS)
    if p == "/api/workspaces/w1/open": return ok(WS)
    if re.fullmatch(r"/api/workspaces/w1/projects", p): return ok(PROJECTS)
    if p == "/api/workspaces/w1/projects/p1": return ok(P1)
    if p == "/api/workspaces/w1/ask/sessions": return ok(SESSIONS)
    if p == "/api/files": return ok({"files": []})
    if p == "/api/filetypes": return ok(FILETYPES)
    if p == "/api/profile": return ok({"user_id": "u1", "field": "", "department": "", "research_topic": "", "level": "", "study_year": "", "preferred_language": "en", "extra_answers": None})
    if re.fullmatch(r"/api/workspaces/w1/projects/p1/ask", p):
        body = route.request.post_data or ""
        return ok(ASK_CITE if "citation" in body else ASK_PLAIN)
    return ok({"items": [], "total": 0, "page": 1, "size": 20, "pages": 0, "workspaces": [], "projects": [], "files": [], "sessions": [], "results": []})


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

            pg.goto(BASE + "/workspace/w1/project/p1", wait_until="load"); pg.wait_for_timeout(2500)

            # --- 1. loading: thinking-indicator muncul dengan label ---
            tag = "thinking"
            pg.evaluate("""() => { window.__thinkingSeen = false;
              const check = () => { if (document.querySelector('[data-testid=thinking-indicator]')) window.__thinkingSeen = true; };
              check();
              new MutationObserver(check).observe(document.body, {subtree: true, childList: true}); }""")
            pg.fill("textarea", "what about citation test")
            pg.keyboard.press("Enter"); pg.wait_for_timeout(400)
            ti = pg.locator("[data-testid=thinking-indicator]")
            if ti.count() == 0 and not pg.evaluate("window.__thinkingSeen"):
                bad.append((w, tag, "thinking-indicator tidak muncul saat loading"))
            elif ti.count() > 0 and ti.first.inner_text().strip() == "":
                bad.append((w, tag, "thinking-indicator tanpa label teks"))
            pg.screenshot(path=f"{OUT}/m8b4-thinking-{w}.png")
            pg.wait_for_timeout(1500)

            # --- 2. citation panel: tidak ada ```json di DOM, panel muncul ---
            tag = "citation"
            body = pg.content()
            if "```json" in body:
                bad.append((w, tag, "fence ```json masih bocor di DOM"))
            if "Note: The segment" in body:
                bad.append((w, tag, "baris Note internal masih tampil"))
            panel = pg.locator("[data-testid=citation-panel]")
            cards = pg.locator("[data-testid=citation-card]")
            if panel.count() == 0:
                bad.append((w, tag, "citation-panel tidak muncul"))
            elif cards.count() != 2:
                bad.append((w, tag, f"kartu citation {cards.count()} != 2"))
            else:
                t = cards.first.inner_text()
                if "methodology.pdf" not in t or "1" not in t or "120 students" not in t:
                    bad.append((w, tag, f"kartu citation kurang isi: {t[:120]!r}"))
                # teks jawaban bersih tetap ada
                if "mixed-methods design" not in body:
                    bad.append((w, tag, "teks jawaban bersih hilang"))
            pg.screenshot(path=f"{OUT}/m8b4-citation-{w}.png")

            # klik kartu -> snippet penuh (aria-expanded)
            if cards.count() == 2:
                cards.first.click(); pg.wait_for_timeout(300)
                pg.screenshot(path=f"{OUT}/m8b4-citation-open-{w}.png")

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
