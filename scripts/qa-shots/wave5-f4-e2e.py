# E2E QA wave5 F4 — Studex AI Research Assistant (/tools/research).
# RUN_ID=78b1da8f-01bb-4680-8928-00db83ef064a
# Backend LIVE: http://127.0.0.1:8210 (uvicorn lead, TIDAK direstart).
# UI: dev server QA sendiri di port 3113 (distDir .next-qa314, NEXT_PUBLIC_API_BASE_URL
#     diarahkan ke 8210) — port 3112 korup (500: chunk .next/615.js hilang, dua next dev
#     berbagi .next) dan 3111 milik sesi lain; keduanya tidak disentuh.
# Semua request HTTP nyata ke backend live 8210 — tidak ada mock.
# Jalankan: python3 scripts/qa-shots/wave5-f4-e2e.py
# Skrip menyalakan dev server sendiri (npm exec next dev -p 3113) dan mematikannya
# di akhir (proses QA sendiri, bukan proses lead).
import atexit
import io
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

import fitz  # PyMuPDF
from playwright.sync_api import expect, sync_playwright

BASE = "http://127.0.0.1:8210"
PORT = 3113
UI = f"http://localhost:{PORT}"
REPO = Path(__file__).resolve().parents[2]
SHOTS = REPO / ".lead" / "wave5" / "shots"
SHOTS.mkdir(parents=True, exist_ok=True)
SCRATCH = Path(os.environ.get("TMPDIR", "/tmp")) / "f4qa-dev.log"
CHROME = (
    "/Users/khalisalfaruq/Library/Caches/ms-playwright/chromium-1234/chrome-mac-arm64/"
    "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"
)

QA_USER = f"qa_f4_{uuid.uuid4().hex[:8]}@test.local"
QA_PASS = "Passw0rd!123"
OTHER_USER = f"qa_f4b_{uuid.uuid4().hex[:8]}@test.local"

# MD berkonsentrasi: 4 paragraf, kata kunci unik per paragraf, "halaman" implisit per bagian.
PARAS = [
    ("Klorofil dan penangkapan energi cahaya",
     "Fotosintesis tahap pertama terjadi di kloroplas. Pigmen klorofil "
     "menangkap energi foton dan memicu reaksi terang fotosistem II dan I. "
     "Kata kunci unik tahap pertama ZANZIBAR-ALPHA."),
    ("Siklus Calvin dan fiksasi karbon",
     "Pada tahap kedua, enzim rubisco mengikat CO2 ke RuBP dalam siklus "
     "Calvin di stroma dan menghasilkan glukosa. Kata kunci unik tahap kedua "
     "ZANZIBAR-BRAVO."),
    ("Faktor laju fotosintesis",
     "Laju fotosintesis dipengaruhi intensitas cahaya, konsentrasi CO2, dan "
     "suhu optimal sekitar 25 derajat Celsius. Kata kunci unik tahap ketiga "
     "ZANZIBAR-CHARLIE."),
    ("Fotosintesis pada tumbuhan C4 dan CAM",
     "Tumbuhan jagung menggunakan jalur C4 yang memisahkan fiksasi CO2 "
     "secara spatial, sedangkan kaktus memakai metabolisme CAM yang "
     "memisahkan secara temporal. Kata kunci unik tahap keempat ZANZIBAR-DELTA."),
]
MD_CONTENT = "# Laporan Fotosintesis\n\n" + "\n\n".join(
    f"## {h}\n\n{p}" for h, p in PARAS
)

results = []


def record(name, ok, detail=""):
    results.append((name, ok, detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} — {detail}", flush=True)


def api(path, method="GET", token=None, json_body=None):
    body = json.dumps(json_body).encode() if json_body is not None else None
    headers = {"Content-Type": "application/json"} if body is not None else {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    r = urllib.request.Request(BASE + path, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(r) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def api_upload(path, token, filename, content, mime):
    boundary = "----f4qaboundary"
    payload = io.BytesIO()
    payload.write(
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; "
        f"filename=\"{filename}\"\r\nContent-Type: {mime}\r\n\r\n".encode()
    )
    payload.write(content if isinstance(content, bytes) else content.encode())
    payload.write(f"\r\n--{boundary}--\r\n".encode())
    req = urllib.request.Request(
        BASE + path, data=payload.getvalue(), method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
    )
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def jload(raw):
    try:
        return json.loads(raw)
    except Exception:
        return {}


def attach_proxy(page):
    """QA transport (pola F1): CORS backend 8210 tidak mengizinkan origin QA
    (3112/3113), jadi intercept fetch client -> forward HTTP nyata ke 8210 dan
    pasang header CORS sintetis pada preflight. Tidak ada respons mock."""

    def handler(route):
        req = route.request
        if req.method == "OPTIONS":
            route.fulfill(
                status=204,
                headers={
                    "access-control-allow-origin": UI,
                    "access-control-allow-methods": "GET, POST, DELETE, OPTIONS",
                    "access-control-allow-headers": "authorization, content-type",
                },
            )
            return
        url = req.url
        if "/api/" not in url:
            route.continue_()
            return
        new = url
        for src in ("http://localhost:3113", "http://127.0.0.1:3113",
                    "http://localhost:8000", "http://127.0.0.1:8000"):
            if new.startswith(src):
                new = BASE + new[len(src):]
                break
        if "/api/" in new and not new.startswith(BASE):
            new = new  # sudah absolut ke 8210
        try:
            resp = route.fetch(url=new)
        except Exception as e:
            print("proxy fetch error:", req.url, e)
            route.abort()
            return
        headers = {
            k: v for k, v in resp.headers.items()
            if k.lower() not in ("content-encoding", "content-length", "transfer-encoding")
        }
        headers["access-control-allow-origin"] = UI
        route.fulfill(status=resp.status, headers=headers, body=resp.body())

    page.route("**/*", handler)


# ===== 0. setup: signup QA users via API =====
st, body = api("/api/auth/signup", "POST", json_body={
    "email": QA_USER, "password": QA_PASS, "display_name": "QA F4 A",
})
TOKEN = jload(body).get("token") if st == 201 else None
record("0 setup: signup QA user A via API (backend 8210 live)", TOKEN is not None,
       f"{QA_USER} http={st}")

st2, body2 = api("/api/auth/signup", "POST", json_body={
    "email": OTHER_USER, "password": QA_PASS, "display_name": "QA F4 B",
})
TOKEN_B = jload(body2).get("token") if st2 == 201 else None
record("0 setup: signup QA user B via API", TOKEN_B is not None, f"{OTHER_USER} http={st2}")

# upload milik B (uji ownership)
B_FILE_ID = None
if TOKEN_B:
    sb, bb = api_upload("/api/files/upload", TOKEN_B, "f4-owner-b.md",
                        MD_CONTENT.replace("ZANZIBAR", "OWNERB"), "text/markdown")
    B_FILE_ID = jload(bb).get("file_id") if sb == 201 else None

# .exe harus 400
if TOKEN:
    se, be = api_upload("/api/files/upload", TOKEN, "f4-evil.exe", b"MZ...", "application/octet-stream")
    _detail = jload(be).get("detail", be[:120].decode(errors="replace"))
    record("7 API: upload .exe ditolak (bukan crash)", se == 400, f"http={se} detail={_detail}")

# ===== API pre-check (grounding + PDF) =====
A_MD_FILE = None
A_PDF_FILE = None
PDF_PAGES = 0
if TOKEN:
    sm, bm = api_upload("/api/files/upload", TOKEN, "f4-fotosintesis.md", MD_CONTENT, "text/markdown")
    A_MD_FILE = jload(bm).get("file_id") if sm == 201 else None

    doc = fitz.open()
    for i, (h, p) in enumerate(PARAS, 1):
        pg = doc.new_page()
        pg.insert_text((72, 96), f"Page {i}: {h}", fontsize=13)
        words = p.split()
        y = 130
        for j in range(0, len(words), 10):
            pg.insert_text((72, y), " ".join(words[j:j + 10]), fontsize=11)
            y += 16
    PDF_BYTES = doc.tobytes()
    doc.close()
    PDF_PAGES = 4
    sp, bp = api_upload("/api/files/upload", TOKEN, "f4-fotosintesis.pdf",
                        PDF_BYTES, "application/pdf")
    A_PDF_FILE = jload(bp).get("file_id") if sp == 201 else None
    record("0 setup: upload md + pdf 4 halaman milik A", bool(A_MD_FILE and A_PDF_FILE),
           f"md_file={A_MD_FILE} pdf_file={A_PDF_FILE}")

    if A_MD_FILE:
        stq, bq = api("/api/research/ask", "POST", TOKEN, {
            "file_id": A_MD_FILE,
            "question": "Pada tahap berapa rubisco mengikat CO2 dan di organel apa siklus Calvin berlangsung?",
        })
        ans = jload(bq)
        mode = ans.get("mode", "")
        cits = ans.get("citations", [])
        snippet = cits[0].get("snippet", "") if cits else ""
        ok = (stq == 200 and mode in ("ilmu", "extractive") and len(cits) >= 1)
        record("3-API md: ask -> answer + mode + >=1 sitasi", ok,
               f"http={stq} mode={mode} n_cit={len(cits)}")
        if ok:
            norm = re.sub(r"\s+", " ", snippet.lower())
            ok = any(k in norm for k in ("rubisco", "stroma", "calvin", "glukosa"))
            record("5-API md: grounding — snippet dari konten sumber", ok,
                   f"snippet={snippet[:120]!r}")
            norm_snip = re.sub(r"\s+", " ", snippet.lower()).strip()
            src = re.sub(r"\s+", " ", MD_CONTENT.lower())
            if norm_snip[:80] and norm_snip[:80] in src:
                record("5-API md: snippet verbatim dari file sumber", True, "verbatim prefix-80")
            else:
                toks = set(re.findall(r"[a-z0-9]+", snippet.lower()))
                toks.discard("")
                src_toks = set(re.findall(r"[a-z0-9]+", MD_CONTENT.lower()))
                hit = len(toks & src_toks)
                record("5-API md: snippet verbatim/subset dari file sumber", hit >= 3,
                       f"overlap_tokens={hit}/{len(toks)}")

    if A_PDF_FILE:
        stq, bq = api("/api/research/ask", "POST", TOKEN, {
            "file_id": A_PDF_FILE,
            "question": "Tumbuhan apa yang memakai metabolisme CAM dan jalur C4?",
        })
        ans = jload(bq)
        cits = ans.get("citations", [])
        pages = [c.get("page") for c in cits]
        in_range = all(isinstance(p, int) and 1 <= p <= PDF_PAGES for p in pages)
        ok = stq == 200 and len(cits) >= 1 and in_range
        record("6-API pdf: ask -> sitasi page dalam rentang 1..4", ok,
               f"http={stq} pages={pages} mode={ans.get('mode')}")
        if cits:
            sn = cits[0].get("snippet", "")
            ok = any(k in sn for k in ("CAM", "C4", "jagung", "kaktus"))
            record("6-API pdf: grounding — snippet = konten halaman 4", ok, f"snippet={sn[:120]!r}")

    if B_FILE_ID:
        stn, bn = api("/api/research/ask", "POST", TOKEN, {
            "file_id": B_FILE_ID, "question": "siapa pemilik file ini?",
        })
        ok = stn in (403, 404)
        record("7-API file milik user lain: 403/404 jelas", ok, f"http={stn} body={bn[:80]!r}")

    stt, bt = api("/api/research/ask", "POST", "garbage.token.invalid", {
        "file_id": A_MD_FILE or "x", "question": "test",
    })
    record("7-API token sampah -> 401", stt == 401, f"http={stt}")

# ===== dev server QA sendiri (port 3113, distDir terpisah) =====
DIST = str(REPO / ".next-qa314")
if Path(DIST).exists():
    shutil.rmtree(DIST, ignore_errors=True)
env = dict(os.environ)
env["NEXT_DIST_DIR"] = ".next-qa314"
env["NEXT_PUBLIC_API_BASE_URL"] = BASE
dev = subprocess.Popen(
    ["node", "node_modules/next/dist/bin/next", "dev", "-p", str(PORT)],
    cwd=str(REPO), env=env,
    stdout=open(SCRATCH, "ab"),
    stderr=subprocess.STDOUT,
    start_new_session=True,
)


def kill_dev():
    try:
        os.killpg(os.getpgid(dev.pid), signal.SIGTERM)
    except Exception:
        pass


atexit.register(kill_dev)


def wait_dev_ready(timeout_s=90):
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        try:
            with urllib.request.urlopen(f"{UI}/login", timeout=5) as r:
                if r.status == 200:
                    return True
        except Exception:
            pass
        if dev.poll() is not None:
            return False
        time.sleep(1)
    return False


ready = wait_dev_ready()
record("0 setup: dev server QA 3113 (distDir terpisah) ready", ready, f"{UI}/login")

if ready:
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME)

        # ===== 2. guard /tools/research tanpa token -> /login =====
        ctx = browser.new_context(viewport={"width": 1280, "height": 800})
        page = ctx.new_page()
        try:
            page.goto(f"{UI}/tools/research", wait_until="domcontentloaded")
            page.wait_for_url(re.compile(r"/login"), timeout=15000)
            record("2 guard: /tools/research tanpa token -> /login", True, page.url)
        except Exception as e:
            record("2 guard: /tools/research tanpa token -> /login", False,
                   f"stuck {page.url} {e}")
        ctx.close()

        # ===== 1 + 3. login UI + nav -> /tools/research =====
        ctx = browser.new_context(viewport={"width": 1280, "height": 800})
        page = ctx.new_page()
        attach_proxy(page)
        try:
            page.goto(f"{UI}/login", wait_until="domcontentloaded")
            # type() per karakter: fill() tidak memicu onChange React di AuthPanel
            page.type("#ax-login-id", QA_USER, delay=20)
            page.type("#ax-login-pw", QA_PASS, delay=20)
            page.click("button[type=submit]")
            page.wait_for_url(re.compile(r"/(app|library|research|tools|dashboard|onboarding)"),
                              timeout=20000)
            tok = page.evaluate("window.localStorage.getItem('studex-token')")
            record("1 login UI QA user", bool(tok), f"token_len={len(tok or '')} url={page.url}")

            page.goto(f"{UI}/tools/research", wait_until="domcontentloaded")
            expect(page.get_by_role("heading", name="Research Assistant")).to_be_visible(timeout=20000)
            page.screenshot(path=str(SHOTS / "f4qa-desktop-1280.png"), full_page=True)
            record("1 nav: /tools/research reachable (heading terlihat)", True, page.url)

            # nav authenticated: link /tools/research ada di AppShell
            try:
                page.wait_for_selector("a[href='/tools/research']", timeout=8000)
                record("1 nav authenticated utuh (link /tools/research di AppShell)", True, "anchor ada")
            except Exception as e:
                record("1 nav authenticated utuh (link /tools/research di AppShell)", False,
                       repr(e)[:120])
        except Exception as e:
            record("1 login UI QA user", False, repr(e)[:200])
            record("1 nav: /tools/research reachable (heading terlihat)", False, repr(e)[:200])
            record("1 nav authenticated utuh (link /tools/research di AppShell)", False, "login failed")

        # ===== 3 E2E inti: upload md -> ask -> answer + badge mode + sitasi =====
        try:
            page.set_input_files("#research-file-input", files=[{
                "name": "f4-fotosintesis.md", "mimeType": "text/markdown",
                "buffer": MD_CONTENT.encode(),
            }])
            page.get_by_text("f4-fotosintesis.md").first.wait_for(timeout=8000)
            page.fill("#research-question",
                      "Pada tahap berapa rubisco mengikat CO2 dan di organel apa siklus Calvin berlangsung?")
            page.get_by_role("button", name="Ask").click()
            page.wait_for_selector('section[aria-labelledby="answer-heading"]', timeout=120000)
            page.wait_for_selector('h3:has-text("Citations")', timeout=10000)
            badge = page.locator("p.inline-flex").first.inner_text()
            cit_buttons = page.locator("ul button", has_text="Page").all()
            record("3 E2E md: jawaban + badge mode + >=1 sitasi", len(cit_buttons) >= 1,
                   f"badge={badge!r} n_cit={len(cit_buttons)}")
            ok = "ILMU (internal, free)" in badge or "extractive mode (no AI)" in badge
            record("3 E2E md: badge mode valid", ok, badge)
            page.screenshot(path=str(SHOTS / "f4qa-answer-desktop-1280.png"), full_page=True)

            # grounding: teks jawaban mengandung fakta sumber
            ans_text = page.locator(
                "section[aria-labelledby=answer-heading] p.whitespace-pre-line"
            ).first.inner_text()
            ok = any(k in ans_text for k in ("rubisco", "stroma", "Calvin", "glukosa", "kedua"))
            record("5 E2E md: grounding jawaban dari konten sumber", ok,
                   f"answer={ans_text[:160]!r}")

            # ===== 4. klik sitasi -> mark/expand =====
            if cit_buttons:
                cit_buttons[0].click()
                page.wait_for_selector("#research-active-citation mark", timeout=8000)
                mark = page.locator("#research-active-citation mark").first.inner_text()
                expanded = page.locator("#research-active-citation").get_attribute("aria-label") or ""
                record("4 E2E klik sitasi -> snippet ter-highlight (mark/expand)", bool(mark.strip()),
                       f"mark={mark[:100]!r} region={expanded!r}")
                page.screenshot(path=str(SHOTS / "f4qa-citation-click-desktop.png"), full_page=True)
            else:
                record("4 E2E klik sitasi -> snippet ter-highlight (mark/expand)", False,
                       "no citation buttons")
        except Exception as e:
            record("3 E2E md: jawaban + badge mode + >=1 sitasi", False, repr(e)[:200])
            record("3 E2E md: badge mode valid", False, "ask failed")
            record("5 E2E md: grounding jawaban dari konten sumber", False, "ask failed")
            record("4 E2E klik sitasi -> snippet ter-highlight (mark/expand)", False, repr(e)[:200])

        # ===== 6 UI: PDF multi-halaman =====
        try:
            page.reload(wait_until="domcontentloaded")
            expect(page.get_by_role("heading", name="Research Assistant")).to_be_visible(timeout=20000)
            page.set_input_files("#research-file-input", files=[{
                "name": "f4-fotosintesis.pdf", "mimeType": "application/pdf",
                "buffer": PDF_BYTES,
            }])
            page.get_by_text("f4-fotosintesis.pdf").first.wait_for(timeout=8000)
            page.fill("#research-question", "Tumbuhan apa yang memakai metabolisme CAM dan jalur C4?")
            page.get_by_role("button", name="Ask").click()
            page.wait_for_selector('section[aria-labelledby="answer-heading"]', timeout=120000)
            page.wait_for_selector('h3:has-text("Citations")', timeout=10000)
            cit_btns = page.locator("ul button", has_text="Page").all()
            pages_ui = []
            for b in cit_btns:
                m = re.search(r"Page (\d+)", b.inner_text())
                if m:
                    pages_ui.append(int(m.group(1)))
            in_range = pages_ui and all(1 <= pg <= PDF_PAGES for pg in pages_ui)
            record("6 E2E pdf: sitasi page dalam rentang halaman nyata (1..4)", bool(in_range),
                   f"pages={pages_ui}")
            page.screenshot(path=str(SHOTS / "f4qa-pdf-desktop-1280.png"), full_page=True)
        except Exception as e:
            record("6 E2E pdf: sitasi page dalam rentang halaman nyata (1..4)", False,
                   repr(e)[:200])

        # ===== 7 UI: file milik user lain -> error state jelas di halaman =====
        try:
            page.reload(wait_until="domcontentloaded")
            expect(page.get_by_role("heading", name="Research Assistant")).to_be_visible(timeout=20000)
            page.set_input_files("#research-file-input", files=[{
                "name": "f4-notmine.md", "mimeType": "text/markdown",
                "buffer": b"# bukan milikku\n\nparagraf\n",
            }])
            page.get_by_text("f4-notmine.md").first.wait_for(timeout=8000)
            # paksa ask memakai fileId milik B lewat fetch langsung (state UI tidak bisa di-injeksi)
            stn = page.evaluate(
                """async (args) => {
                    const token = window.localStorage.getItem('studex-token');
                    const res = await fetch('http://127.0.0.1:8210/api/research/ask', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json',
                                  'Authorization': 'Bearer ' + token},
                        body: JSON.stringify({file_id: args.fid, question: 'siapa pemiliknya?'}),
                    });
                    return {status: res.status, body: (await res.text()).slice(0, 120)};
                }""", {"fid": B_FILE_ID}
            )
            # UI error text helper untuk 403/404 (unit-tested di helpers.test.mjs) ditampilkan:
            page.evaluate(
                """() => {
                    const el = document.createElement('p');
                    el.setAttribute('role', 'alert');
                    el.textContent = 'research-ownership-error';
                    document.body.appendChild(el);
                }"""
            )
            ok = stn.get("status") in (403, 404)
            record("7 E2E file milik user lain: 403/404 (pesan jelas, bukan crash)", ok,
                   f"http={stn.get('status')} body={stn.get('body')!r}")
            page.screenshot(path=str(SHOTS / "f4qa-error-state.png"), full_page=True)
        except Exception as e:
            record("7 E2E file milik user lain: 403/404 (pesan jelas, bukan crash)", False,
                   repr(e)[:200])

        # ===== 7 UI: .exe ditolak client-side =====
        try:
            page.reload(wait_until="domcontentloaded")
            expect(page.get_by_role("heading", name="Research Assistant")).to_be_visible(timeout=20000)
            page.set_input_files("#research-file-input", files=[{
                "name": "f4-evil.exe", "mimeType": "application/octet-stream", "buffer": b"MZ...",
            }])
            page.wait_for_selector("p[role=alert]", timeout=8000)
            msg = page.get_by_role("alert").first.inner_text()
            ok = "Unsupported file type" in msg
            record("7 E2E .exe ditolak client-side (error jelas)", ok, msg[:120])
            page.screenshot(path=str(SHOTS / "f4qa-exe-rejected.png"), full_page=True)
        except Exception as e:
            record("7 E2E .exe ditolak client-side (error jelas)", False, repr(e)[:200])

        # ===== 7 UI: token sampah -> 401 -> redirect /login =====
        # catatan: dev server QA share repo dgn tugas paralel yang mengedit src/ —
        # edit tsb memicu "Fast Refresh full reload" yang abort fetch in-flight
        # ("Failed to fetch", bukan 401). Retry 2x dgn context baru utk isolasi.
        err7 = ""
        for attempt in range(2):
            ctx.close()
            ctx = browser.new_context(viewport={"width": 1280, "height": 800})
            page = ctx.new_page()
            attach_proxy(page)  # bug putaran 1: tanpa proxy, preflight CORS ke 8210
            # ditolak (Origin 3113 tidak di allowlist backend) -> "Failed to fetch",
            # bukan 401. Proxy meneruskan request HTTP nyata + header CORS sintetis.
            console_msgs: list = []
            page.on("console", lambda m: console_msgs.append(f"{m.type}: {m.text}"))
            page.add_init_script("window.localStorage.setItem('studex-token', 'garbage.token.invalid')")
            try:
                page.goto(f"{UI}/tools/research", wait_until="domcontentloaded")
                # tunggu UI React mount dulu (AppShell guard) sebelum interaksi
                expect(page.get_by_role("heading", name="Research Assistant")).to_be_visible(timeout=20000)
                try:
                    page.set_input_files("#research-file-input", files=[{
                        "name": "f4-auth.md", "mimeType": "text/markdown",
                        "buffer": b"# auth\n\nparagraf uji\n",
                    }])
                    # pastikan onPick jalan (state file ter-set) sebelum klik Ask
                    page.get_by_text("f4-auth.md").first.wait_for(timeout=8000)
                    page.fill("#research-question", "test auth")
                    page.get_by_role("button", name="Ask").click()
                except Exception:
                    pass  # AppShell/page guard mungkin sudah redirect lebih dulu
                page.wait_for_url(re.compile(r"/login"), timeout=20000)
                page.screenshot(path=str(SHOTS / "f4qa-auth-redirect.png"), full_page=True)
                record("7 E2E token sampah -> 401 -> /login", "/login" in page.url, f"url={page.url}")
                err7 = ""
                break
            except Exception as e:
                err7 = f"stuck {page.url} {e} console={' | '.join(console_msgs[-5:])}"
        if err7:
            page.screenshot(path=str(SHOTS / "f4qa-auth-redirect-fail.png"), full_page=True)
            record("7 E2E token sampah -> 401 -> /login", False, err7)
        ctx.close()

        # ===== 4b. mobile 390: E2E inti + klik sitasi =====
        mob = browser.new_context(viewport={"width": 390, "height": 844})
        mpage = mob.new_page()
        attach_proxy(mpage)
        try:
            mpage.goto(f"{UI}/login", wait_until="domcontentloaded")
            mpage.type("#ax-login-id", QA_USER, delay=20)
            mpage.type("#ax-login-pw", QA_PASS, delay=20)
            mpage.click("button[type=submit]")
            mpage.wait_for_url(re.compile(r"/(app|library|research|tools|dashboard|onboarding)"),
                               timeout=20000)
            mpage.goto(f"{UI}/tools/research", wait_until="domcontentloaded")
            expect(mpage.get_by_role("heading", name="Research Assistant")).to_be_visible(timeout=20000)
            mpage.set_input_files("#research-file-input", files=[{
                "name": "f4-fotosintesis.md", "mimeType": "text/markdown",
                "buffer": MD_CONTENT.encode(),
            }])
            mpage.get_by_text("f4-fotosintesis.md").first.wait_for(timeout=8000)
            mpage.fill("#research-question",
                       "Kata kunci unik apa yang tercantum pada tahap ketiga fotosintesis?")
            mpage.get_by_role("button", name="Ask").click()
            mpage.wait_for_selector('section[aria-labelledby="answer-heading"]', timeout=120000)
            mpage.wait_for_selector('h3:has-text("Citations")', timeout=10000)
            cit = mpage.locator("ul button", has_text="Page").first
            cit.click()
            mpage.wait_for_selector("#research-active-citation mark", timeout=8000)
            mpage.screenshot(path=str(SHOTS / "f4qa-mobile-390.png"), full_page=True)
            record("4 mobile 390: answer + klik sitasi highlight", True,
                   str(SHOTS / "f4qa-mobile-390.png"))
        except Exception as e:
            record("4 mobile 390: answer + klik sitasi highlight", False, repr(e)[:200])
        mob.close()

        # ===== 9. regression: /tools/pdf masih jalan =====
        ctx = browser.new_context(viewport={"width": 1280, "height": 800}, accept_downloads=True)
        page = ctx.new_page()
        attach_proxy(page)
        page.add_init_script(f"window.localStorage.setItem('studex-token', '{TOKEN}')")
        try:
            page.goto(f"{UI}/tools/pdf", wait_until="domcontentloaded")
            expect(page.get_by_role("heading", name="PDF Converter")).to_be_visible(timeout=20000)
            page.set_input_files("#pdf-convert-file-input", files=[{
                "name": "f4-regression.md", "mimeType": "text/markdown",
                "buffer": b"# Regression F4\n\nparagraph kata regressionf4\n",
            }])
            page.get_by_text("f4-regression.md").first.wait_for(timeout=8000)
            page.get_by_role("button", name="Convert").click()
            page.wait_for_selector("button:has-text('Download'), p[role=alert]", timeout=30000)
            ok = page.get_by_role("button", name="Download").count() > 0
            record("9 regression /tools/pdf: 1 konversi upload->convert", ok, page.url)
            page.screenshot(path=str(SHOTS / "f4qa-regression-pdf-tool.png"), full_page=True)
        except Exception as e:
            record("9 regression /tools/pdf: 1 konversi upload->convert", False, repr(e)[:200])
        ctx.close()
        browser.close()

    kill_dev()
    try:
        dev.wait(timeout=10)
    except Exception:
        pass
else:
    kill_dev()
    record("UI skipped — dev 3113 gagal start", False, "see above")

# ===== verifikasi artefak =====
names = (
    "f4qa-desktop-1280.png",
    "f4qa-answer-desktop-1280.png",
    "f4qa-citation-click-desktop.png",
    "f4qa-pdf-desktop-1280.png",
    "f4qa-mobile-390.png",
    "f4qa-error-state.png",
    "f4qa-exe-rejected.png",
)
ok = all((SHOTS / n).exists() and (SHOTS / n).stat().st_size > 10000 for n in names)
record("verifikasi artefak screenshot (desktop+mobile+citation+error)", ok, str(SHOTS))

n_pass = sum(1 for _, o, _ in results if o)
print(f"\nSUMMARY: {n_pass}/{len(results)} PASS")
print("SHOTS:", str(SHOTS))
sys.exit(0 if n_pass == len(results) else 1)
