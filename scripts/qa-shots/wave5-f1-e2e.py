# E2E QA wave5 F1 — Studex PDF converter.
# Backend LIVE: http://127.0.0.1:8210 (uvicorn lead, TIDAK direstart).
# UI LIVE: http://localhost:3111 (dev OWL, route /tools/pdf, TIDAK disentuh).
# CATATAN TRANSPORT (temuan QA): UI 3111 di-bake NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
# (dari .env.local), dan backend 8210 hanya mengizinkan CORS origin http://localhost:3000
# (CORS_ORIGINS default) — fetch langsung dari 3111 ke 8000/8210 diblok browser (preflight 400).
# Workaround QA transparan: page.route proxy 8000->8210 + header CORS sintetis pada preflight.
# Semua request adalah HTTP nyata ke backend live 8210 (respons byte-asli). Tidak ada mock.
# Jalankan: /usr/local/bin/python3 scripts/qa-shots/wave5-f1-e2e.py
import json
import re
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

import fitz  # PyMuPDF
from playwright.sync_api import expect, sync_playwright

BASE = "http://127.0.0.1:8210"
UI = "http://localhost:3111"
REPO = Path(__file__).resolve().parents[2]
SHOTS = REPO / ".lead" / "wave5" / "shots"
SHOTS.mkdir(parents=True, exist_ok=True)
DOWNLOAD_DIR = Path(
    "/Users/khalisalfaruq/.hermes/profiles/test-automation-engineer/cache/scratch/wave5-qa-downloads"
)
DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
CHROME = (
    "/Users/khalisalfaruq/Library/Caches/ms-playwright/chromium-1234/chrome-mac-arm64/"
    "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"
)

PDF_TEXT = "Studex QA wave5 F1: integration risk lives here."
_doc = fitz.open()
_pg = _doc.new_page()
_pg.insert_text((72, 96), PDF_TEXT, fontsize=12)
PDF_BYTES = _doc.tobytes()
_doc.close()
MD_TEXT = b"# Title\nparagraph\n- bullet\n"

# QA2 T2 retest: md panjang (>=150 kata + bullet + heading multi) untuk round-trip
# multi-halaman; bandingkan word-count input vs teks PDF output.
# Token = kata alfanumerik; em-dash/pure-punctuation di-skip (Base14/WinAnsi
# mengubah U+2014 saat ekstraksi — bukan konten yang hilang).
_sect = [
    (
        f"## Section {i} Alpha Beta Gamma Delta Epsilon Zeta Eta Theta",
        f"Paragraph {i} kata acak unik: "
        + " ".join(f"wd{i}{j}" for j in range(40)),
        [f"- bullet {i}a tag{i}x{i}", f"- bullet {i}b tag{i}y{i}"],
    )
    for i in range(1, 9)
]
MD_LONG = "# QA2 Long Document Header One\n" + "\n\n".join(
    f"{h}\n\n{p}\n\n" + "\n".join(b) for h, p, b in _sect
)


def _content_words(text: str) -> set:
    return {w for w in re.split(r"[\s]+", text) if w and re.search(r"[A-Za-z0-9]", w)}


MD_LONG_WORDS = _content_words(MD_LONG)
PDF_MIME = "application/pdf"

QA_USER = f"qa_e2e_{uuid.uuid4().hex[:8]}@test.local"
QA_PASS = "Passw0rd!123"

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


def attach_proxy(page):
    """QA transport: rewrite fetch UI 8000 -> backend live 8210, pasang header CORS."""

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
        new = req.url.replace("http://localhost:8000", BASE).replace(
            "http://127.0.0.1:8000", BASE
        )
        if new == req.url:
            route.continue_()
            return
        try:
            resp = route.fetch(url=new)
        except Exception as e:
            print("proxy fetch error:", req.url, e)
            route.abort()
            return
        headers = {
            k: v
            for k, v in resp.headers.items()
            if k.lower() not in ("content-encoding", "content-length", "transfer-encoding")
        }
        headers["access-control-allow-origin"] = UI
        route.fulfill(status=resp.status, headers=headers, body=resp.body())

    page.route("**/api/**", handler)


st, body = api("/api/auth/signup", "POST", json_body={
    "email": QA_USER, "password": QA_PASS, "display_name": "QA E2E F1",
})
TOKEN = json.loads(body)["token"] if st == 201 else None
record("0 setup: signup QA via API (backend 8210 live)", TOKEN is not None, f"{QA_USER} http={st}")

# ---- 7. regression guard PDF korup: upload .pdf non-PDF -> 400 ----
if TOKEN:
    import io
    _boundary = "----qa2boundary2188"
    _payload = io.BytesIO()
    _payload.write(
        f"--{_boundary}\r\nContent-Disposition: form-data; name=\"file\"; "
        f"filename=\"corrupt.pdf\"\r\nContent-Type: application/pdf\r\n\r\n".encode()
    )
    _payload.write(b"THIS IS NOT A PDF AT ALL just plain text masquerading as pdf")
    _payload.write(f"\r\n--{_boundary}--\r\n".encode())
    _req = urllib.request.Request(
        BASE + "/api/files/upload",
        data=_payload.getvalue(),
        method="POST",
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": f"multipart/form-data; boundary={_boundary}",
        },
    )
    try:
        with urllib.request.urlopen(_req) as _r:
            _st, _body = _r.status, _r.read()
    except urllib.error.HTTPError as _e:
        _st, _body = _e.code, _e.read()
    try:
        _detail = json.loads(_body).get("detail", "")
    except Exception:
        _detail = _body[:200].decode(errors="replace")
    record(
        "7 API: upload .pdf non-PDF (fake) ditolak 400",
        _st == 400,
        f"http={_st} detail={_detail}",
    )
else:
    record("7 API: upload .pdf non-PDF (fake) ditolak 400", False, "no token")

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME)

    # ---- 1. login guard ----
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    try:
        page.goto(f"{UI}/tools/pdf", wait_until="domcontentloaded")
        page.wait_for_url(re.compile(r"/login"), timeout=10000)
        record("1 guard login: /tools/pdf tanpa token -> /login", True, page.url)
    except Exception as e:
        record("1 guard login: /tools/pdf tanpa token -> /login", False, f"stuck {page.url} {e}")
    ctx.close()

    # ---- 2. pdf -> md (desktop 1440) ----
    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, accept_downloads=True)
    ctx.add_init_script(f"window.localStorage.setItem('studex-token', '{TOKEN}')")
    page = ctx.new_page()
    attach_proxy(page)
    try:
        page.goto(f"{UI}/tools/pdf", wait_until="domcontentloaded")
        expect(page.get_by_role("heading", name="PDF Converter")).to_be_visible(timeout=15000)
        page.set_input_files(
            "#pdf-convert-file-input",
            files=[{"name": "qa-source.pdf", "mimeType": "application/pdf", "buffer": PDF_BYTES}],
        )
        page.get_by_text("qa-source.pdf").first.wait_for(timeout=5000)
        page.get_by_role("button", name="Convert").click()
        page.wait_for_selector("button:has-text('Download'), p[role=alert]", timeout=30000)
        if page.get_by_role("button", name="Download").count() == 0:
            alerts = [a.inner_text()[:120] for a in page.get_by_role("alert").all()]
            record("2 pdf -> md convert + download teks sumber", False, f"alerts={alerts}")
        else:
            with page.expect_download(timeout=30000) as dl_info:
                page.get_by_role("button", name="Download").first.click()
            dl = dl_info.value
            out = DOWNLOAD_DIR / dl.suggested_filename
            dl.save_as(str(out))
            content = out.read_bytes().decode(errors="replace")
            ok = dl.suggested_filename.endswith(".md") and "integration risk" in content
            record(
                "2 pdf -> md convert + download teks sumber",
                ok,
                f"{dl.suggested_filename} ({len(content)} chars)",
            )
            page.screenshot(path=str(SHOTS / "qa2-desktop-1440.png"), full_page=True)
    except Exception as e:
        record("2 pdf -> md convert + download teks sumber", False, repr(e)[:200])

    # ---- 3. md -> pdf round-trip pendek (halaman sama) ----
    try:
        page.reload(wait_until="domcontentloaded")
        expect(page.get_by_role("heading", name="PDF Converter")).to_be_visible(timeout=15000)
        page.set_input_files(
            "#pdf-convert-file-input",
            files=[{"name": "qa-roundtrip.md", "mimeType": "text/markdown", "buffer": MD_TEXT}],
        )
        page.get_by_text("qa-roundtrip.md").first.wait_for(timeout=5000)
        page.get_by_role("button", name="Convert").click()
        page.wait_for_selector("button:has-text('Download'), p[role=alert]", timeout=30000)
        if page.get_by_role("button", name="Download").count() == 0:
            alerts = [a.inner_text()[:120] for a in page.get_by_role("alert").all()]
            record("3 md -> pdf round-trip", False, f"alerts={alerts}")
        else:
            with page.expect_download(timeout=30000) as dl_info:
                page.get_by_role("button", name="Download").first.click()
            dl = dl_info.value
            out = DOWNLOAD_DIR / dl.suggested_filename
            dl.save_as(str(out))
            raw = out.read_bytes()
            pdf = fitz.open(stream=raw, filetype="pdf")
            text = "\n".join(pg.get_text() for pg in pdf)
            ok = (
                dl.suggested_filename.endswith(".pdf")
                and raw.startswith(b"%PDF-")
                and all(w in text for w in ("Title", "paragraph", "bullet"))
            )
            record(
                "3 md -> pdf round-trip (%PDF- + teks kembali)",
                ok,
                f"{dl.suggested_filename} pages={len(pdf)} chars={len(text)}",
            )
            pdf.close()
    except Exception as e:
        record("3 md -> pdf round-trip", False, repr(e)[:200])

    # ---- 3b. QA2 T2: md PANJANG -> pdf, semua teks hadir, multi-halaman ----
    try:
        page.reload(wait_until="domcontentloaded")
        expect(page.get_by_role("heading", name="PDF Converter")).to_be_visible(timeout=15000)
        page.set_input_files(
            "#pdf-convert-file-input",
            files=[{
                "name": "qa2-long.md",
                "mimeType": "text/markdown",
                "buffer": MD_LONG.encode(),
            }],
        )
        page.get_by_text("qa2-long.md").first.wait_for(timeout=5000)
        page.get_by_role("button", name="Convert").click()
        page.wait_for_selector("button:has-text('Download'), p[role=alert]", timeout=60000)
        if page.get_by_role("button", name="Download").count() == 0:
            alerts = [a.inner_text()[:160] for a in page.get_by_role("alert").all()]
            record("3b QA2 md panjang -> pdf multi-halaman, teks utuh", False, f"alerts={alerts}")
        else:
            with page.expect_download(timeout=60000) as dl_info:
                page.get_by_role("button", name="Download").first.click()
            dl = dl_info.value
            out = DOWNLOAD_DIR / dl.suggested_filename
            dl.save_as(str(out))
            raw = out.read_bytes()
            pdf = fitz.open(stream=raw, filetype="pdf")
            text = "\n".join(pg.get_text() for pg in pdf)
            pdf_words = _content_words(text)
            missing = MD_LONG_WORDS - pdf_words
            wc_in, wc_out = len(MD_LONG_WORDS), len(pdf_words)
            ok = (
                dl.suggested_filename.endswith(".pdf")
                and raw.startswith(b"%PDF-")
                and len(pdf) >= 2
                and not missing
            )
            record(
                "3b QA2 md panjang -> pdf multi-halaman, teks utuh",
                ok,
                f"{dl.suggested_filename} pages={len(pdf)} unique_words in={wc_in} "
                f"out={wc_out} missing={sorted(missing)[:10] or 'NONE'}",
            )
            page.screenshot(path=str(SHOTS / "qa2-md-long-result.png"), full_page=True)
            pdf.close()
    except Exception as e:
        record("3b QA2 md panjang -> pdf multi-halaman, teks utuh", False, repr(e)[:200])

    # ---- 3c. QA2: Clean old files -> pesan status (N files / No old files) ----
    try:
        btn = page.get_by_role("button", name="Clean old files")
        btn.scroll_into_view_if_needed()
        btn.click()
        # polling kondisi (bukan sleep): tunggu pesan hasil muncul
        import time as _t
        _msg = ""
        _t0 = _t.time()
        while _t.time() - _t0 < 20:
            _msgs = [
                m.inner_text().strip()
                for m in page.locator("p[role=status]").all()
                if m.inner_text().strip()
            ]
            if any("deleted" in m or "No old files" in m for m in _msgs):
                _msg = next(m for m in _msgs if "deleted" in m or "No old files" in m)
                break
            page.wait_for_timeout(300)
        ok = bool(re.search(r"(\d+ files? deleted|1 file deleted|No old files to delete)", _msg))
        record("3c QA2 tombol Clean old files -> pesan hasil", ok, f"msg={_msg!r}")
        page.screenshot(path=str(SHOTS / "qa2-cleanup.png"), full_page=True)
    except Exception as e:
        record("3c QA2 tombol Clean old files -> pesan hasil", False, repr(e)[:200])

    # ---- 8. QA2 regression UI: upload .pdf korup via UI -> 400, error jelas ----
    try:
        page.reload(wait_until="domcontentloaded")
        expect(page.get_by_role("heading", name="PDF Converter")).to_be_visible(timeout=15000)
        page.set_input_files(
            "#pdf-convert-file-input",
            files=[{
                "name": "qa2-corrupt.pdf",
                "mimeType": PDF_MIME,
                "buffer": b"NOT A REAL PDF FILE just plain text bytes without %PDF- header",
            }],
        )
        page.get_by_text("qa2-corrupt.pdf").first.wait_for(timeout=5000)
        page.get_by_role("button", name="Convert").click()
        page.wait_for_selector("p[role=alert]", timeout=30000)
        alert = page.get_by_role("alert").first.inner_text()
        crashed = page.locator("text=Application error").count() > 0
        ok = "400" in alert and "corrupt" in alert.lower() and not crashed
        record(
            "8 QA2 UI upload .pdf korup -> 400 error jelas (tidak crash)",
            ok,
            f"alert={alert[:160]!r} crashed={crashed} url={page.url}",
        )
        page.screenshot(path=str(SHOTS / "qa2-corrupt-pdf.png"), full_page=True)
    except Exception as e:
        record("8 QA2 UI upload .pdf korup -> 400 error jelas (tidak crash)", False, repr(e)[:200])
    ctx.close()

    # ---- 6a. mobile 390: state hasil terisi + screenshot ----
    mob = browser.new_context(viewport={"width": 390, "height": 844}, accept_downloads=True)
    mob.add_init_script(f"window.localStorage.setItem('studex-token', '{TOKEN}')")
    mpage = mob.new_page()
    attach_proxy(mpage)
    try:
        mpage.goto(f"{UI}/tools/pdf", wait_until="domcontentloaded")
        expect(mpage.get_by_role("heading", name="PDF Converter")).to_be_visible(timeout=15000)
        mpage.set_input_files(
            "#pdf-convert-file-input",
            files=[{"name": "qa-mobile.pdf", "mimeType": PDF_MIME, "buffer": PDF_BYTES}],
        )
        mpage.get_by_text("qa-mobile.pdf").first.wait_for(timeout=5000)
        mpage.get_by_role("button", name="Convert").click()
        mpage.wait_for_selector("button:has-text('Download'), p[role=alert]", timeout=30000)
        filled = mpage.get_by_role("button", name="Download").count() > 0
        mpage.screenshot(path=str(SHOTS / "qa2-mobile-390.png"), full_page=True)
        record("6 mobile 390 hasil terisi + screenshot", filled, str(SHOTS / "qa2-mobile-390.png"))
    except Exception as e:
        record("6 mobile 390 hasil terisi + screenshot", False, repr(e)[:200])

    # ---- 4. .exe ditolak client-side ----
    try:
        mpage.set_input_files(
            "#pdf-convert-file-input",
            files=[{"name": "evil.exe", "mimeType": "application/octet-stream", "buffer": b"MZ"}],
        )
        mpage.wait_for_selector("p[role=alert]:has-text('Unsupported')", timeout=5000)
        msg = mpage.get_by_role("alert").first.inner_text()
        record("4 .exe ditolak client-side", "Unsupported file type" in msg, msg[:100])
    except Exception as e:
        record("4 .exe ditolak client-side", False, repr(e)[:200])
    mob.close()

    # ---- 5. token sampah -> 401 -> /login ----
    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, accept_downloads=True)
    ctx.add_init_script("window.localStorage.setItem('studex-token', 'garbage.token.invalid')")
    page = ctx.new_page()
    attach_proxy(page)
    try:
        page.goto(f"{UI}/tools/pdf", wait_until="domcontentloaded")
        try:
            expect(page.get_by_role("heading", name="PDF Converter")).to_be_visible(timeout=6000)
            page.set_input_files(
                "#pdf-convert-file-input",
                files=[{"name": "qa-auth.pdf", "mimeType": PDF_MIME, "buffer": PDF_BYTES}],
            )
            page.get_by_text("qa-auth.pdf").first.wait_for(timeout=5000)
            page.get_by_role("button", name="Convert").click()
        except Exception:
            pass  # AppShell mungkin sudah redirect lebih dulu
        page.wait_for_url(re.compile(r"/login"), timeout=10000)
        tok = page.evaluate("window.localStorage.getItem('studex-token')")
        record("5 token sampah -> 401 -> /login", "/login" in page.url, f"token={tok!r}")
    except Exception as e:
        record("5 token sampah -> 401 -> /login", False, f"stuck {page.url} {e}")
    ctx.close()
    browser.close()

# ---- 6b. verifikasi artefak screenshot ----
names = (
    "qa2-desktop-1440.png",
    "qa2-mobile-390.png",
    "qa2-md-long-result.png",
    "qa2-cleanup.png",
    "qa2-corrupt-pdf.png",
)
ok = all((SHOTS / n).exists() and (SHOTS / n).stat().st_size > 10000 for n in names)
record("6 verifikasi screenshot QA2 (desktop+mobile+md-long+cleanup+corrupt)", ok, str(SHOTS))

n_pass = sum(1 for _, o, _ in results if o)
print(f"\nSUMMARY: {n_pass}/{len(results)} PASS")
print("SHOTS:", str(SHOTS))
sys.exit(0 if n_pass == len(results) else 1)
