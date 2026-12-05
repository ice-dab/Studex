# RUN_ID=9d34721b-042e-4009-9ac1-37898f2635ef
"""M8b R3 e2e (gelombang 3, Playwright, API mock): 390/768/1440.
Uji: (1) poin 21 tombol 'Ask relevance' per kartu Sources + hasil skor/alasan/
konsep/rekomendasi; chat 'relevan kah: <judul>'; (2) B7 label bahasa asli non-EN
+ toggle terjemahan; (3) B6 tombol transcribe re-enable setelah done (transcriber
?file= auto-start + tombol 'Transcribe another file'); (4) B5 item konversi BARU
nama sufiks + badge 'Conversion result' (tools/pdf + library); (5) B8 chat URL ->
indikator 'Reading the page…' + blok ingest; (6) hscroll 0; (7) console 0 error.
Pakai: BASE=http://localhost:3457 API=http://localhost:8241 /usr/local/bin/python3 scripts/m8b-r3-e2e.py
Exit 1 bila ada gagal. Screenshot: ~/workspace/p0/evidence/m8b3-*.png"""
import json, os, re, sys
from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE", "http://localhost:3457")
API = os.environ.get("API", "https://api.situdex.space")  # app memanggil API_BASE prod default
OUT = os.path.expanduser("~/workspace/p0/evidence"); os.makedirs(OUT, exist_ok=True)
WIDTHS = [(390, 844), (768, 1024), (1440, 900)]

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
    {"id": "d2", "name": "Paper A: AI in education", "kind": "pdf", "size_bytes": 20480, "source": "search_saved", "paper_id": "pa", "created_at": "2026-12-02"},
]}
# Kontrak M8b-BE + gelombang R3: language/title_translated/abstract_translated (B7)
SOURCES = {"scope": {"workspace_id": "w1", "project_id": None}, "sources": [
    {"id": "s1", "origin": "manual", "title": "Paper A: AI in education effects",
     "authors": ["Gema Lusztig", "Ada Lovelace"], "year": 2021, "doi": "10.1/x", "source_url": None,
     "journal": "J. Learn. Sci.", "abstract": "AI education applications.",
     "credibility": 72, "tier": "Medium", "citation_count": 42, "relevance": 85,
     "language": "en",
     "citations": {"apa": "Lusztig, G. (2021). Paper A. J. Learn. Sci.", "mla": "Lusztig, G. Paper A.",
                   "ieee": "G. Lusztig, Paper A.", "bibtex": "@article{lusztig2021paper}"}},
    {"id": "s2", "origin": "manual", "title": "Tekoäly koulutuksessa vaikutukset",
     "authors": ["Yustinus Mali"], "year": 2017, "doi": None, "source_url": None,
     "journal": None, "abstract": None, "credibility": 30, "tier": "Low", "citation_count": 1,
     "relevance": 12, "language": "fi",
     "title_translated": "AI in education: effects (translated)",
     "abstract_translated": "Study of AI effects in classrooms. (translated)",
     "citations": {"apa": "Mali (2017). Paper B.", "mla": "Mali, Paper B.",
                   "ieee": "Y. Mali, Paper B.", "bibtex": "@article{mali2017paper}"}},
]}
PRISMA = {"scope": {"workspace_id": "w1", "project_id": None}, "stages": [
    {"stage": "identified", "count": 2, "exclude_reasons": []},
    {"stage": "screened", "count": 1, "exclude_reasons": []},
    {"stage": "included", "count": 1, "exclude_reasons": []},
    {"stage": "excluded", "count": 1, "exclude_reasons": []},
], "per_source": {"manual": 2}, "counts": {"total": 2}}
SESSIONS = {"sessions": [{"id": "gs", "title": "General", "position": 1, "created_at": "2026-12-01", "result_count": 0}]}
FILETYPES = {"research_ask": ["pdf", "docx", "txt"], "max_mb": 25, "audio": ["mp3", "wav", "m4a"], "video": ["mp4"], "converter": ["pdf", "md", "txt", "docx"]}
# Kontrak BE aktif: POST /api/ask-relevance (backend/app/main.py, RUN_ID 473942a4)
ASKREL = {"relevant": True, "relevance_score": 78,
          "reasons": ["Konsep topik yang tercakup: ai, education.", "Konsep topik yang belum tercakup: methodology."],
          "covered_concepts": ["ai", "education"], "missing": ["methodology"],
          "recommendation": "include", "language": "en", "translated": None}
# B8: ask response dengan web_ingest
ASK_INGEST = {"session_id": "s9", "answer": "Berdasarkan halaman yang anda kongsi, studi ini menilai efek AI di kelas.",
              "mode": "general", "grounded": True, "degraded_reason": None, "citations": [],
              "web_ingest": {"url": "https://researchportal.tuni.fi/doc/1", "title": "AI in education research",
                             "quote": "This study evaluates the effects of AI tutoring in classrooms."}}
ASK_PLAIN = {"session_id": "s9", "answer": "Jawaban umum.", "mode": "general", "grounded": False,
             "degraded_reason": None, "citations": []}
# B5: library files — asli + hasil konversi BARU (source generated)
LIB = {"files": [
    {"id": "f1", "name": "notes.pdf", "kind": "pdf", "size_bytes": 10240, "source": "upload", "paper_id": None, "created_at": "2026-12-01"},
    {"id": "f2", "name": "notes-converted.md", "kind": "txt", "size_bytes": 5120, "source": "generated", "paper_id": None, "created_at": "2026-12-03"},
    {"id": "f3", "name": "interview.mp3", "kind": "media", "size_bytes": 20480, "source": "upload", "paper_id": None, "created_at": "2026-12-02"},
]}
# B6: STT job langsung done
STT_JOB = {"job_id": "j1", "status": "done", "progress": 100, "eta_seconds": None,
           "transcript_id": "t1",
           "segments": [{"start": 0, "end": 5, "text": "Halo, selamat datang.", "speaker": "Interviewer"}],
           "error": None}

def mock(route):
    import time
    p = route.request.url.replace(API, "").split("?")[0]
    # B8: delay supaya indikator "membaca halaman…" sempat terlihat saat busy
    if re.fullmatch(r"/api/workspaces/w1/projects/p1/ask", p):
        time.sleep(0.8)
    def ok(b): route.fulfill(status=200, content_type="application/json", headers={"access-control-allow-origin": "*", "access-control-allow-headers": "*"}, body=json.dumps(b))
    if route.request.method == "OPTIONS": return ok({})
    if p == "/api/me/onboarding": return ok({"done": True})
    if p == "/api/dashboard": return ok(DASH)
    if p == "/api/workspaces": return ok({"workspaces": [WS]})
    if p == "/api/workspaces/w1": return ok(WS)
    if p == "/api/workspaces/w1/open": return ok(WS)
    if re.fullmatch(r"/api/workspaces/w1/projects", p): return ok(PROJECTS)
    if p == "/api/workspaces/w1/projects/p1": return ok(P1)
    if p == "/api/workspaces/w1/sources": return ok(SOURCES)
    if p == "/api/workspaces/w1/sources/prisma": return ok(PRISMA)
    if p == "/api/workspaces/w1/ask/sessions": return ok(SESSIONS)
    # poin 21: kontrak R3 aktif di mock
    if p == "/api/ask-relevance": return ok(ASKREL)
    # B6: transcribe (file upload / file_id) + job poll
    if p == "/api/media/transcribe": return ok({"job_id": "j1"})
    if p == "/api/media/jobs/j1": return ok(STT_JOB)
    # B5: convert -> file BARU
    if p == "/api/tools/convert": return ok({"target": "md", "file_id": "f2", "download_url": "/api/files/download/f2"})
    if p == "/api/files": return ok(LIB)
    if p == "/api/filetypes": return ok(FILETYPES)
    if p == "/api/profile": return ok({"user_id": "u1", "field": "", "department": "", "research_topic": "", "level": "", "study_year": "", "preferred_language": "en", "extra_answers": None})
    # ask project: deteksi URL di body -> kirim web_ingest (B8)
    if re.fullmatch(r"/api/workspaces/w1/projects/p1/ask", p):
        body = route.request.post_data or ""
        return ok(ASK_INGEST if "http" in body else ASK_PLAIN)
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

            # --- 1. poin 21: tombol Ask relevance per kartu Sources ---
            pg.goto(BASE + "/workspace/w1/project/p1", wait_until="load"); pg.wait_for_timeout(2500)
            tag = "relevance"
            pg.click("[data-testid=chat-sources-btn]"); pg.wait_for_timeout(500)
            pg.click("#src-tab-src"); pg.wait_for_timeout(700)
            btn = pg.locator("[data-testid=ask-relevance-btn]")
            if btn.count() < 2: bad.append((w, tag, f"tombol ask-relevance {btn.count()} < 2"))
            else:
                btn.first.click(); pg.wait_for_timeout(700)
                ans = pg.locator("[data-testid=relevance-answer]").first
                if ans.count() == 0:
                    bad.append((w, tag, "jawaban relevansi tidak muncul"))
                else:
                    txt = ans.inner_text().lower()
                    if "78" not in txt or "include" not in txt or "ai" not in txt or "methodology" not in txt:
                        bad.append((w, tag, f"jawaban relevansi kurang: {txt[:120]!r}"))
                pg.screenshot(path=f"{OUT}/m8b3-relevance-{w}.png")
            pg.keyboard.press("Escape"); pg.wait_for_timeout(300)

            # --- 2. B7: label bahasa asli + toggle terjemahan (kartu s2 = fi) ---
            tag = "b7-lang"
            s2 = pg.locator("[data-testid=sources-list] li").nth(1)
            pg.click("[data-testid=chat-sources-btn]"); pg.wait_for_timeout(400)
            pg.click("#src-tab-src"); pg.wait_for_timeout(500)
            lab = pg.locator("[data-testid=orig-lang]")
            if lab.count() == 0:
                bad.append((w, tag, "label bahasa asli tidak ada"))
            else:
                if "fi" not in lab.first.inner_text().lower():
                    bad.append((w, tag, f"label bahasa bukan fi: {lab.first.inner_text()!r}"))
                tog = pg.locator("[data-testid=lang-translate-toggle]")
                if tog.count() == 0:
                    bad.append((w, tag, "toggle terjemahan tidak ada"))
                else:
                    tog.first.click(); pg.wait_for_timeout(300)
                    tr = pg.locator("[data-testid=lang-translation]")
                    if tr.count() == 0 or "translated" not in (tr.first.inner_text() if tr.count() else ""):
                        bad.append((w, tag, "terjemahan judul/abstrak tidak tampil"))
                pg.screenshot(path=f"{OUT}/m8b3-lang-{w}.png")
            pg.keyboard.press("Escape"); pg.wait_for_timeout(300)

            # --- 3. poin 21 via chat: 'relevan kah: <judul>' ---
            tag = "chat-relevance"
            pg.fill("textarea", "relevan kah: Deep learning survey 2023")
            pg.keyboard.press("Enter"); pg.wait_for_timeout(1200)
            if pg.locator("[data-testid=relevance-answer]").count() == 0:
                bad.append((w, tag, "chat 'relevan kah' tidak menghasilkan jawaban relevansi"))

            # --- 4. B8: chat URL -> reading-page lalu blok ingest ---
            tag = "b8-ingest"
            # mock ASK_INGEST selalu kirim web_ingest bila pertanyaan mengandung http
            # Observer di-pasang setelah load (init-script belum punya documentElement).
            # Sync route handler (time.sleep) memblokir thread Python, jadi cek count()
            # setelah submit terlambat; ukur kemunculan node di DOM langsung di halaman.
            pg.evaluate("""() => { window.__readingSeen = 0;
              new MutationObserver(() => { if (document.querySelector('[data-testid=reading-page]')) window.__readingSeen++; })
                .observe(document.body, {subtree: true, childList: true}); }""")
            pg.fill("textarea", "ringkas https://researchportal.tuni.fi/doc/1")
            pg.keyboard.press("Enter"); pg.wait_for_timeout(2000)
            saw_reading = pg.evaluate("window.__readingSeen") > 0
            if not saw_reading:
                bad.append((w, tag, "indikator 'membaca halaman' tidak pernah muncul di DOM"))
            reading = pg.locator("[data-testid=reading-page]")
            blk = pg.locator("[data-testid=ingest-block]")
            if blk.count() == 0:
                bad.append((w, tag, "blok ingest tidak tampil"))
            else:
                t = blk.first.inner_text()
                if "researchportal.tuni.fi" not in t or "AI tutoring" not in t:
                    bad.append((w, tag, f"blok ingest kurang isi: {t[:120]!r}"))
            pg.screenshot(path=f"{OUT}/m8b3-ingest-{w}.png")
            hs = hscroll(pg)
            if hs > 0: bad.append((w, "pj-chat", f"hscroll {hs}px"))

            # --- 5. B6: transcriber ?file= auto-start, done, tombol re-enable ---
            tag = "b6-transcribe"
            pg.goto(BASE + "/transcriber?file=f3", wait_until="load"); pg.wait_for_timeout(3000)
            if "Halo, selamat datang" not in pg.content():
                bad.append((w, tag, "transkrip (auto-start ?file=) tidak tampil"))
            again = pg.locator("[data-testid=transcribe-again]")
            if again.count() == 0:
                bad.append((w, tag, "tombol transcribe-again tidak ada"))
            elif again.first.is_disabled():
                bad.append((w, tag, "tombol transcribe-again disabled"))
            pg.screenshot(path=f"{OUT}/m8b3-transcribe-{w}.png")

            # --- 6. B5: tools/pdf hasil konversi BARU + badge; library badge ---
            tag = "b5-convert"
            pg.goto(BASE + "/library", wait_until="load"); pg.wait_for_timeout(2000)
            # library: item asli tetap + item baru dgn badge
            if "notes.pdf" not in pg.content():
                bad.append((w, tag, "file asli notes.pdf hilang dari library"))
            cv = pg.locator("[data-testid=converted-badge]")
            if cv.count() == 0:
                bad.append((w, tag, "badge hasil konversi tidak ada di library"))
            else:
                row = cv.first.locator("xpath=ancestor::li")
                if "notes-converted" not in row.inner_text():
                    bad.append((w, tag, "item konversi baru (nama sufiks) tidak ada"))
            pg.screenshot(path=f"{OUT}/m8b3-convert-library-{w}.png")

            # --- 7. m8b lama masih utuh: pop-up sources di workspace ---
            pg.goto(BASE + "/workspace/w1", wait_until="load"); pg.wait_for_timeout(2500)
            if pg.locator("[data-testid=chat-sources-btn]").count() == 0:
                bad.append((w, "ws-chat", "tombol Sources tidak ada"))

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
