# E2E QA wave7 FRONTEND — Workspace -> Projects UI (Studex).
# RUN_ID=b3461dc8-bd2e-44f2-b513-5ee211eca2d9
# Backend lead 8210 HIDUP tapi memuat kode lama (tanpa /api/workspaces) dan
# TIDAK BOLEH direstart. Pola wave5: jalankan instance uvicorn SENDIRI dari
# kode wave7 di port 8212 (DB sqlite + workspace dir terpisah, extractive mode),
# proxy Playwright meneruskan fetch UI ke sana (CORS sintetis di preflight).
# Semua request HTTP nyata — tidak ada mock respons.
# UI dev QA: port 3114, NEXT_DIST_DIR=.next-qa314w7.
# Jalankan: python3 scripts/qa-shots/wave7-e2e.py
import atexit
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

from playwright.sync_api import expect, sync_playwright

BASE = "http://127.0.0.1:8212"
PORT = 3114
UI = f"http://localhost:{PORT}"
REPO = Path(__file__).resolve().parents[2]
SHOTS = REPO / ".lead" / "wave7" / "shots"
SHOTS.mkdir(parents=True, exist_ok=True)
SCRATCH = Path(os.environ.get("TMPDIR", "/tmp")) / "wave7-dev.log"
CHROME = (
    "/Users/khalisalfaruq/Library/Caches/ms-playwright/chromium-1234/chrome-mac-arm64/"
    "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"
)

QA_USER = f"qa_w7_{uuid.uuid4().hex[:8]}@test.local"
QA_PASS = "Passw0rd!123"

MD_CONTENT = """# Laporan Fotosintesis

## Klorofil dan penangkapan energi cahaya

Fotosintesis tahap pertama terjadi di kloroplas. Pigmen klorofil
menangkap energi foton. Kata kunci unik tahap pertama ZANZIBAR-ALPHA.

## Siklus Calvin dan fiksasi karbon

Pada tahap kedua, enzim rubisco mengikat CO2 ke RuBP dalam siklus
Calvin di stroma. Kata kunci unik tahap kedua ZANZIBAR-BRAVO.
"""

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


def jload(raw):
    try:
        return json.loads(raw)
    except Exception:
        return {}


def attach_proxy(page):
    def handler(route):
        req = route.request
        if req.method == "OPTIONS":
            route.fulfill(
                status=204,
                headers={
                    "access-control-allow-origin": UI,
                    "access-control-allow-methods": "GET, POST, DELETE, PATCH, OPTIONS",
                    "access-control-allow-headers": "authorization, content-type",
                },
            )
            return
        url = req.url
        if "/api/" not in url:
            route.continue_()
            return
        new = url
        for src in (f"http://localhost:{PORT}", f"http://127.0.0.1:{PORT}",
                    "http://localhost:8000", "http://127.0.0.1:8000"):
            if new.startswith(src):
                new = BASE + new[len(src):]
                break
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


# ===== 0. backend QA sendiri (kode wave7, port 8212) =====
BACKEND_DIR = REPO / "backend"
DB_PATH = Path(os.environ.get("TMPDIR", "/tmp")) / f"wave7-qa-{uuid.uuid4().hex[:8]}.db"
WS_DIR = Path(os.environ.get("TMPDIR", "/tmp")) / f"wave7-ws-{uuid.uuid4().hex[:8]}"
benv = dict(os.environ)
benv["DATABASE_URL"] = f"sqlite:///{DB_PATH}"
benv["STUDX_WORKSPACE_DIR"] = str(WS_DIR)
benv["STUDX_CLEANUP_DISABLED"] = "1"
benv["RESEARCH_LLM_PROVIDER"] = "extractive"
backend = subprocess.Popen(
    [str(BACKEND_DIR / ".venv/bin/uvicorn"), "app.main:app", "--host", "127.0.0.1", "--port", "8212"],
    cwd=str(BACKEND_DIR), env=benv, stdout=open(SCRATCH, "ab"), stderr=subprocess.STDOUT,
    start_new_session=True,
)


def kill_backend():
    try:
        os.killpg(os.getpgid(backend.pid), signal.SIGTERM)
    except Exception:
        pass


atexit.register(kill_backend)


def wait_backend(timeout_s=60):
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        try:
            with urllib.request.urlopen(f"{BASE}/api/health", timeout=5) as r:
                if r.status == 200:
                    return True
        except Exception:
            pass
        if backend.poll() is not None:
            return False
        time.sleep(1)
    return False


ready = wait_backend()
record("0 backend QA wave7 (8212, kode wave7, DB terpisah) ready", ready, f"{BASE}/api/health")

# signup user throwaway
st, body = api("/api/auth/signup", "POST", json_body={
    "email": QA_USER, "password": QA_PASS, "display_name": "QA W7",
})
TOKEN = jload(body).get("token") if st == 201 else None
record("0 signup user throwaway via API", TOKEN is not None, f"{QA_USER} http={st}")

# ===== 1. dev server Next QA (port 3114, distDir terpisah) =====
DIST = str(REPO / ".next-qa314w7")
if Path(DIST).exists():
    shutil.rmtree(DIST, ignore_errors=True)
env = dict(os.environ)
env["NEXT_DIST_DIR"] = ".next-qa314w7"
env["NEXT_PUBLIC_API_BASE_URL"] = BASE
dev = subprocess.Popen(
    ["node", "node_modules/next/dist/bin/next", "dev", "-p", str(PORT)],
    cwd=str(REPO), env=env,
    stdout=open(SCRATCH, "ab"), stderr=subprocess.STDOUT,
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


dev_ready = wait_dev_ready()
record("0 dev server QA 3114 (distDir terpisah) ready", dev_ready, f"{UI}/login")

WID = PID = None

if ready and TOKEN and dev_ready:
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME)
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        attach_proxy(page)
        try:
            # ===== 1. login =====
            page.goto(f"{UI}/login", wait_until="domcontentloaded")
            page.type("#ax-login-id", QA_USER, delay=15)
            page.type("#ax-login-pw", QA_PASS, delay=15)
            page.click("button[type=submit]")
            page.wait_for_url(re.compile(r"/(dashboard|onboarding)"), timeout=20000)
            tok = page.evaluate("window.localStorage.getItem('studex-token')")
            record("1 login UI user throwaway", bool(tok), f"url={page.url}")

            # ===== 2. /workspace: auto-create default workspace + list =====
            page.goto(f"{UI}/workspace", wait_until="domcontentloaded")
            expect(page.locator("main h1").first).to_be_visible(timeout=20000)
            page.wait_for_selector("text=My Workspace", timeout=15000)
            record("2 /workspace: GET auto-create default 'My Workspace'", True, "My Workspace tampil")
            page.screenshot(path=str(SHOTS / "w7-workspace-list-1280.png"), full_page=True)

            # nav link Workspace ada di AppShell
            page.wait_for_selector("a[href='/workspace']", timeout=8000)
            record("2 nav AppShell: link /workspace ada", True, "anchor ada")

            # ===== 3. new project =====
            page.click("text=New Project")
            page.fill("input[id^='np-']", "Thesis Fotosintesis")
            page.get_by_role("button", name=re.compile("Save|Create")).click()
            page.wait_for_selector("text=Thesis Fotosintesis", timeout=10000)
            record("3 /workspace: new project dibuat (POST) dan muncul di list", True, "Thesis Fotosintesis")
            # ambil wid/pid — poll (read-after-write race sqlite di server QA)
            stw, bw = api("/api/workspaces", token=TOKEN)
            WID = jload(bw)["workspaces"][0]["id"]
            PID = None
            for _ in range(10):
                stp, bp = api(f"/api/workspaces/{WID}/projects", token=TOKEN)
                projs = jload(bp).get("projects", [])
                if projs:
                    PID = projs[0]["id"]
                    break
                time.sleep(1)
            if not PID:
                # fallback: ambil dari href kartu project di DOM
                href = page.locator("a[href*='/project/']").first.get_attribute("href")
                if href:
                    m = re.search(r"/workspace/([^/]+)/project/([^/]+)", href)
                    if m:
                        WID, PID = m.group(1), m.group(2)
            if not PID:
                raise RuntimeError("PID tidak ketemu setelah create project")

            page.screenshot(path=str(SHOTS / "w7-workspace-newproject-1280.png"), full_page=True)

            # ===== 4. project page: upload dokumen =====
            page.goto(f"{UI}/workspace/{WID}/project/{PID}", wait_until="domcontentloaded")
            expect(page.locator("main h1").first).to_be_visible(timeout=20000)
            page.wait_for_selector("text=Thesis Fotosintesis", timeout=15000)
            page.set_input_files("#proj-file-input", files=[{
                "name": "w7-fotosintesis.md", "mimeType": "text/markdown",
                "buffer": MD_CONTENT.encode(),
            }])
            page.wait_for_selector("text=w7-fotosintesis.md", timeout=30000)
            record("4 project: upload .md (POST .../upload) muncul di list dokumen", True, "w7-fotosintesis.md")
            page.screenshot(path=str(SHOTS / "w7-project-upload-1280.png"), full_page=True)

            # ===== 5. project ask + citations =====
            page.fill("#ws-ask-question", "Di organel apa siklus Calvin berlangsung dan enzim apa yang mengikat CO2?")
            page.get_by_role("button", name=re.compile("^(Ask|Tanya)$")).click()
            page.wait_for_selector("text=Citations", timeout=120000)
            cit = page.locator("ul button", has_text="w7-fotosintesis.md")
            n_cit = cit.count()
            record("5 project ask: answer + citations (file_name) tampil", n_cit >= 1, f"n_cit={n_cit}")
            page.screenshot(path=str(SHOTS / "w7-project-ask-1280.png"), full_page=True)

            # ===== 6. workspace ask mode + project_name citation =====
            page.goto(f"{UI}/workspace/{WID}", wait_until="domcontentloaded")
            expect(page.locator("main h1").first).to_be_visible(timeout=20000)
            page.fill("#ws-ask-question", "Kata kunci unik apa pada tahap kedua fotosintesis?")
            page.get_by_role("button", name=re.compile("^(Ask|Tanya)$")).click()
            page.wait_for_selector("text=Citations", timeout=120000)
            body_txt = page.locator("section[aria-labelledby=wv-ask-heading]").inner_text()
            has_pname = "Thesis Fotosintesis" in body_txt
            record("6 workspace ask (mode workspace): citation menampilkan project_name", has_pname,
                   "project_name 'Thesis Fotosintesis' ada di citations")
            page.screenshot(path=str(SHOTS / "w7-workspace-ask-1280.png"), full_page=True)

            # ===== 7. history sidebar + reload -> persist =====
            page.reload(wait_until="domcontentloaded")
            expect(page.locator("main h1").first).to_be_visible(timeout=20000)
            page.wait_for_selector("text=Session history", timeout=15000)
            # klik session pertama di sidebar
            sess_btn = page.locator("section[aria-labelledby=wv-ask-heading] ul button").first
            sess_btn.click()
            # tunggu teks JAWABAN (bukan judul session — sidebar sudah memuat judulnya)
            page.wait_for_selector("text=ZANZIBAR-BRAVO", timeout=15000)
            hist_txt = page.locator("section[aria-labelledby=wv-ask-heading]").inner_text()
            ok = "ZANZIBAR-BRAVO" in hist_txt or "Calvin" in hist_txt or "rubisco" in hist_txt.lower()
            record("7 workspace: reload -> session history persist + render results", ok,
                   "jawaban tersimpan tampil setelah reload")
            page.screenshot(path=str(SHOTS / "w7-workspace-history-1280.png"), full_page=True)

            # ===== 7b. project history persist setelah reload =====
            page.goto(f"{UI}/workspace/{WID}/project/{PID}", wait_until="domcontentloaded")
            expect(page.locator("main h1").first).to_be_visible(timeout=20000)
            page.wait_for_selector("text=Thesis Fotosintesis", timeout=15000)
            sess_btn2 = page.locator("section[aria-labelledby=proj-ask-heading] ul button").first
            sess_btn2.click()
            # tunggu teks JAWABAN (bukan judul session di sidebar yang memuat 'Calvin')
            page.wait_for_selector("text=rubisco", timeout=15000)
            ph_txt = page.locator("section[aria-labelledby=proj-ask-heading]").inner_text()
            ok2 = "rubisco" in ph_txt.lower() or "calvin" in ph_txt.lower() or "stroma" in ph_txt.lower()
            record("7b project: reload -> history session project persist", ok2, "hasil ask project tampil")
            page.screenshot(path=str(SHOTS / "w7-project-history-1280.png"), full_page=True)

        except Exception as e:
            import traceback
            traceback.print_exc()
            for name in (
                "1 login UI user throwaway",
                "2 /workspace: GET auto-create default 'My Workspace'",
                "3 /workspace: new project dibuat (POST) dan muncul di list",
                "4 project: upload .md (POST .../upload) muncul di list dokumen",
                "5 project ask: answer + citations (file_name) tampil",
                "6 workspace ask (mode workspace): citation menampilkan project_name",
                "7 workspace: reload -> session history persist + render results",
                "7b project: reload -> history session project persist",
            ):
                if not any(n == name for n, _, _ in results):
                    record(name, False, repr(e)[:200])
            page.screenshot(path=str(SHOTS / "w7-FAIL-state.png"), full_page=True)
        ctx.close()

        # ===== 8. mobile 390: /workspace =====
        mob = browser.new_context(viewport={"width": 390, "height": 844})
        mpage = mob.new_page()
        attach_proxy(mpage)
        try:
            mpage.goto(f"{UI}/login", wait_until="domcontentloaded")
            mpage.type("#ax-login-id", QA_USER, delay=15)
            mpage.type("#ax-login-pw", QA_PASS, delay=15)
            mpage.click("button[type=submit]")
            mpage.wait_for_url(re.compile(r"/(dashboard|onboarding)"), timeout=20000)
            for attempt in range(2):
                try:
                    mpage.goto(f"{UI}/workspace", wait_until="domcontentloaded")
                    break
                except Exception:
                    if attempt == 1:
                        raise
            expect(mpage.locator("main h1").first).to_be_visible(timeout=20000)
            mpage.wait_for_selector("text=My Workspace", timeout=15000)
            hscroll = mpage.evaluate(
                "document.documentElement.scrollWidth > document.documentElement.clientWidth"
            )
            record("8 mobile 390: /workspace utuh, tanpa gulir mendatar", not hscroll, f"hscroll={hscroll}")
            mpage.screenshot(path=str(SHOTS / "w7-workspace-mobile-390.png"), full_page=True)
            mpage.goto(f"{UI}/workspace/{WID}/project/{PID}", wait_until="domcontentloaded")
            expect(mpage.locator("main h1").first).to_be_visible(timeout=20000)
            mpage.wait_for_selector("text=Thesis Fotosintesis", timeout=15000)
            mpage.screenshot(path=str(SHOTS / "w7-project-mobile-390.png"), full_page=True)
        except Exception as e:
            record("8 mobile 390: /workspace utuh, tanpa gulir mendatar", False, repr(e)[:200])
        mob.close()

        # ===== 8b. tablet 768 =====
        tab = browser.new_context(viewport={"width": 768, "height": 1024})
        tpage = tab.new_page()
        attach_proxy(tpage)
        tpage.add_init_script(f"window.localStorage.setItem('studex-token', '{TOKEN}')")
        try:
            tpage.goto(f"{UI}/workspace", wait_until="domcontentloaded")
            expect(tpage.locator("main h1").first).to_be_visible(timeout=20000)
            tpage.wait_for_selector("text=My Workspace", timeout=15000)
            tpage.screenshot(path=str(SHOTS / "w7-workspace-768.png"), full_page=True)
            tpage.goto(f"{UI}/workspace/{WID}/project/{PID}", wait_until="domcontentloaded")
            tpage.wait_for_selector("text=Thesis Fotosintesis", timeout=15000)
            tpage.screenshot(path=str(SHOTS / "w7-project-768.png"), full_page=True)
            record("8b tablet 768: /workspace + project utuh", True, "2 screenshot 768")
        except Exception as e:
            record("8b tablet 768: /workspace + project utuh", False, repr(e)[:200])
        tab.close()

        # ===== 9. regression: /tools/research lama masih jalan =====
        ctx2 = browser.new_context(viewport={"width": 1280, "height": 800})
        page2 = ctx2.new_page()
        attach_proxy(page2)
        page2.add_init_script(f"window.localStorage.setItem('studex-token', '{TOKEN}')")
        try:
            page2.goto(f"{UI}/tools/research", wait_until="domcontentloaded")
            expect(page2.get_by_role("heading", name="Research Assistant")).to_be_visible(timeout=20000)
            record("9 regression: /tools/research lama tetap jalan", True, page2.url)
            page2.screenshot(path=str(SHOTS / "w7-regression-research-1280.png"), full_page=True)
        except Exception as e:
            record("9 regression: /tools/research lama tetap jalan", False, repr(e)[:200])
        ctx2.close()
        browser.close()

    kill_dev()
    kill_backend()
else:
    kill_dev()
    kill_backend()
    record("UI skipped — dev 3114 atau backend 8212 gagal start", False, "see log")

# ===== verifikasi artefak =====
names = [
    "w7-workspace-list-1280.png",
    "w7-workspace-newproject-1280.png",
    "w7-project-upload-1280.png",
    "w7-project-ask-1280.png",
    "w7-workspace-ask-1280.png",
    "w7-workspace-history-1280.png",
    "w7-project-history-1280.png",
    "w7-workspace-mobile-390.png",
    "w7-project-mobile-390.png",
]
ok = all((SHOTS / n).exists() and (SHOTS / n).stat().st_size > 10000 for n in names)
record("verifikasi artefak screenshot (desktop+mobile)", ok, str(SHOTS))

n_pass = sum(1 for _, o, _ in results if o)
print(f"\nSUMMARY: {n_pass}/{len(results)} PASS")
print("SHOTS:", str(SHOTS))
sys.exit(0 if n_pass == len(results) else 1)
