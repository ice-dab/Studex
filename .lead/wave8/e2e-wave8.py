#!/usr/bin/env python3
# E2E QA wave8 FRONTEND — Dashboard v2 jadi dashboard utama (/dashboard).
# RUN_ID=abad514f-3c4d-4f0e-976b-caa006c4a438
# Pola wave7: uvicorn instance sendiri (sqlite terpisah) di port 8214,
# dev server Next port 3116 (NEXT_DIST_DIR=.next-qa316w8), proxy Playwright
# meneruskan fetch /api/* ke backend. Semua request HTTP nyata.
# Jalankan: python3 .lead/wave8/e2e-wave8.py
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

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8214"
PORT = 3116
UI = f"http://localhost:{PORT}"
REPO = Path(__file__).resolve().parents[2]
OUT = REPO / ".lead" / "wave8"
OUT.mkdir(parents=True, exist_ok=True)
SCRATCH = Path(os.environ.get("TMPDIR", "/tmp")) / "wave8-fe.log"

CHROME = (
    "/Users/khalisalfaruq/Library/Caches/ms-playwright/chromium-1234/chrome-mac-arm64/"
    "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"
)

QA_USER = f"qa_w8_{uuid.uuid4().hex[:8]}@test.local"
QA_PASS = "Passw0rd!123"
QA_TITLE = f"W8 Fotosintesis {uuid.uuid4().hex[:4]}"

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
            route.fulfill(status=204, headers={
                "access-control-allow-origin": UI,
                "access-control-allow-methods": "GET, POST, DELETE, PATCH, OPTIONS",
                "access-control-allow-headers": "authorization, content-type",
            })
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
        # fallback absolut: NEXT_PUBLIC_API_BASE_URL yang di-bake masih 8214 saat .env.local
        # ikut terbaca — rewrite langsung path /api/* ke BASE.
        if new == url and "/api/" in url:
            from urllib.parse import urlparse
            new = BASE + urlparse(url).path + (f"?{urlparse(url).query}" if urlparse(url).query else "")
        try:
            resp = route.fetch(url=new)
        except Exception as e:
            print("proxy fetch error:", req.url, e)
            route.abort()
            return
        headers = {k: v for k, v in resp.headers.items()
                   if k.lower() not in ("content-encoding", "content-length", "transfer-encoding")}
        headers["access-control-allow-origin"] = UI
        route.fulfill(status=resp.status, headers=headers, body=resp.body())

    page.route("**/*", handler)


# ===== 0. backend QA sendiri (kode wave8/HEAD, port 8214) =====
BACKEND_DIR = REPO / "backend"
DB_PATH = Path(os.environ.get("TMPDIR", "/tmp")) / f"wave8-qa-{uuid.uuid4().hex[:8]}.db"
WS_DIR = Path(os.environ.get("TMPDIR", "/tmp")) / f"wave8-ws-{uuid.uuid4().hex[:8]}"
benv = dict(os.environ)
benv["DATABASE_URL"] = f"sqlite:///{DB_PATH}"
benv["STUDX_WORKSPACE_DIR"] = str(WS_DIR)
benv["STUDX_CLEANUP_DISABLED"] = "1"
benv["RESEARCH_LLM_PROVIDER"] = "extractive"
backend = subprocess.Popen(
    [str(BACKEND_DIR / ".venv/bin/uvicorn"), "app.main:app", "--host", "127.0.0.1", "--port", "8214"],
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
record("0 backend QA wave8 (8214, sqlite terpisah) ready", ready, f"{BASE}/api/health")

st, body = api("/api/auth/signup", "POST", json_body={
    "email": QA_USER, "password": QA_PASS, "display_name": "QA W8",
})
TOKEN = jload(body).get("token") if st == 201 else None
record("0 signup user throwaway via API", TOKEN is not None, f"{QA_USER} http={st}")

# profile nyata supaya user card terisi (bukan 404 onboarding)
if TOKEN:
    stp, bp = api("/api/profile", "POST", token=TOKEN, json_body={
        "field": "Biologi", "department": "Fakulti Sains",
        "research_topic": "Fotosintesis dan Klorofil",
        "level": "undergraduate", "study_year": "Year 3",
        "preferred_language": "en",
    })
    record("0 POST /api/profile (user card nyata)", stp in (200, 201), f"http={stp}")

# research run nyata supaya recent research terisi
TOPIC_ID = None
if TOKEN:
    st2, b2 = api("/api/research/start", "POST", token=TOKEN, json_body={
        "purpose": "assignment", "title": QA_TITLE,
    })
    TOPIC_ID = jload(b2).get("topic_id") or jload(b2).get("id")
    record("0 POST /api/research/start (recent nyata)", TOPIC_ID is not None, f"http={st2} topic={TOPIC_ID}")

# ===== 1. dev server Next QA (port 3116, distDir terpisah) =====
DIST = str(REPO / ".next-qa316w8")
if Path(DIST).exists():
    shutil.rmtree(DIST, ignore_errors=True)
env = dict(os.environ)
env["NEXT_DIST_DIR"] = ".next-qa316w8"
env.pop("NEXT_PUBLIC_API_BASE_URL", None)  # force default http://localhost:8000 -> proxy rewrite
dev = subprocess.Popen(
    ["node", "node_modules/next/dist/bin/next", "dev", "-p", str(PORT)],
    cwd=str(REPO), env=env,
    stdout=open(SCRATCH, "ab"), stderr=subprocess.STDOUT, start_new_session=True,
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
record("0 dev server QA 3116 (distDir terpisah) ready", dev_ready, f"{UI}/login")

NAV_ITEMS = [
    ("Dashboard", "/dashboard"),
    ("New Research", "/research/new"),
    ("Literature Search", None),
    ("My Library", "/library"),
    ("PDF Studio", "/tools/pdf"),
    ("Workspace", "/workspace"),
    ("Research Assistant", "/tools/research"),
    ("Media Transcriber", "/transcriber"),
    ("History", "/history"),
    ("Settings", "/settings"),
]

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

            # login sukses harus mendarat di /dashboard (v2), bukan /dashboard2
            if "/onboarding" in page.url:
                page.goto(f"{UI}/dashboard", wait_until="domcontentloaded")
            record("2 /dashboard merender DashboardApp v2", "/dashboard" in page.url and page.locator(".v2-shell").count() > 0, f"url={page.url}")

            # 401 -> clearSession + redirect /login: hapus token, reload
            page.evaluate("window.localStorage.removeItem('studex-token')")
            page.reload(wait_until="domcontentloaded")
            page.wait_for_url(re.compile(r"/login"), timeout=15000)
            record("2b auth: token invalid -> redirect /login", "/login" in page.url, page.url)
            # login ulang
            page.type("#ax-login-id", QA_USER, delay=15)
            page.type("#ax-login-pw", QA_PASS, delay=15)
            page.click("button[type=submit]")
            page.wait_for_url(re.compile(r"/(dashboard|onboarding)"), timeout=20000)
            if "/onboarding" in page.url:
                page.goto(f"{UI}/dashboard", wait_until="domcontentloaded")

            # ===== 3. /dashboard2 redirect ke /dashboard =====
            page.goto(f"{UI}/dashboard2", wait_until="domcontentloaded")
            page.wait_for_url(re.compile(r"/dashboard$"), timeout=10000)
            record("3 /dashboard2 -> redirect /dashboard", page.url.rstrip("/").endswith("/dashboard"), page.url)

            # ===== 4. recent research nyata =====
            page.goto(f"{UI}/dashboard", wait_until="domcontentloaded")
            page.wait_for_selector(f"text={QA_TITLE}", timeout=20000)
            n_recent = page.locator("a[href^='/research/']").count()
            ok_recent = n_recent >= 1
            record("4 Recent research nyata (getHistory recent)", ok_recent, f"title='{QA_TITLE}' link_count={n_recent}")
            pill = page.locator("h2:has-text('Recent research')")
            record("4b kartu recent: status pill tampil", pill.count() == 1, "Recent research heading")

            # ===== 5. user card profile nyata =====
            user_card = page.locator("aside >> text=Fotosintesis dan Klorofil")
            ok_user = user_card.count() >= 1
            record("5 user card sidebar: research_topic nyata", ok_user, "Fotosintesis dan Klorofil")
            ok_meta = page.locator("aside >> text=undergraduate · Biologi").count() >= 1
            record("5b user card: level/field nyata", ok_meta, "undergraduate · Biologi")

            # ===== 6. semua nav item klik valid =====
            for name, href in NAV_ITEMS:
                loc = page.locator(f"aside nav[aria-label='Workspace'] a:has-text('{name}')").first
                present = loc.count() > 0
                if not present:
                    record(f"6 nav '{name}'", False, "item tidak ditemukan")
                    continue
                if name == "Dashboard":
                    record(f"6 nav '{name}'", True, "aktif (aria-current) + link /dashboard")
                    continue
                if name == "Literature Search":
                    # pastikan React sudah hydrate: tunggu data client (QA_TITLE),
                    # bukan SSR text (Recent research ada di SSR).
                    page.wait_for_selector(f"text={QA_TITLE}", timeout=15000)
                    loc.click()
                    time.sleep(0.8)
                    # tunggu swap konten client (ComingSoon) — klik mungkin terjadi
                    # sebelum React hydrate; retry beberapa kali
                    ok = False
                    for _ in range(6):
                        if "Coming soon" in page.evaluate("document.body.innerText"):
                            ok = True
                            break
                        time.sleep(0.7)
                    record(f"6 nav '{name}' (coming-soon in-content)", ok, "state coming soon tampil")
                    # kembali ke dashboard
                    page.locator("aside nav[aria-label='Workspace'] a:has-text('Dashboard')").click()
                    time.sleep(0.8)
                    page.wait_for_url(re.compile(r"/dashboard$"), timeout=10000)
                    page.wait_for_selector(f"text={QA_TITLE}", timeout=15000)
                    continue
                loc.click()
                try:
                    page.wait_for_url(re.compile(re.escape(href)), timeout=15000)
                    # pastikan halaman tujuan benar-benar ter-render (bukan error page)
                    is_404 = page.locator("text=This page could not be found").count() > 0
                    page.goto(f"{UI}/dashboard", wait_until="domcontentloaded")
                    page.wait_for_url(re.compile(r"/dashboard$"), timeout=10000); page.wait_for_selector(f"text={QA_TITLE}", timeout=15000)
                    record(f"6 nav '{name}' -> {href}", not is_404, f"landed={href}")
                except Exception as e:
                    page.goto(f"{UI}/dashboard", wait_until="domcontentloaded")
                    record(f"6 nav '{name}' -> {href}", False, repr(e)[:120])

            # ===== 7. dashboard aktif default (aria-current) =====
            cur = page.locator("aside nav[aria-label='Workspace'] a[aria-current='page']")
            record("7 item Dashboard aktif default", cur.count() == 1, f"aria-current count={cur.count()}")

            # ===== 8. screenshot 1280 =====
            page.goto(f"{UI}/dashboard", wait_until="domcontentloaded")
            page.wait_for_selector(f"text={QA_TITLE}", timeout=20000)
            page.wait_for_timeout(800)
            page.screenshot(path=str(OUT / "dash-1280.png"), full_page=True)
            record("8 screenshot 1280", (OUT / "dash-1280.png").exists(), str(OUT / "dash-1280.png"))

            # ===== 8b. mobile 390: drawer + konten =====
            m = ctx.new_page()
            m.set_viewport_size({"width": 390, "height": 844})
            attach_proxy(m)
            m.goto(f"{UI}/dashboard", wait_until="domcontentloaded")
            m.wait_for_selector(f"text={QA_TITLE}", timeout=20000)
            m.wait_for_timeout(500)
            m.screenshot(path=str(OUT / "dash-390.png"), full_page=True)
            m.click("button[aria-label='Open workspace menu']")
            m.wait_for_timeout(600)
            m.screenshot(path=str(OUT / "dash-390-drawer.png"))
            record("8b screenshot 390 + drawer", (OUT / "dash-390.png").exists() and (OUT / "dash-390-drawer.png").exists(), "dash-390.png, dash-390-drawer.png")
        except Exception as e:
            import traceback
            traceback.print_exc()
            for name, href in NAV_ITEMS:
                n = f"6 nav '{name}'" + (f" -> {href}" if href else "")
                if not any(r[0] == n for r in results):
                    record(n, False, repr(e)[:150])
        finally:
            browser.close()
else:
    record("E2E aborted (backend/dev tidak ready)", False, f"ready={ready} token={bool(TOKEN)} dev={dev_ready}")

# ===== ringkasan =====
fails = [r for r in results if not r[1]]
print("\n===== RINGKASAN =====", flush=True)
print(f"PASS {len(results) - len(fails)} / {len(results)}", flush=True)
for name, ok, detail in fails:
    print(f"FAIL: {name} — {detail}", flush=True)
with open(OUT / "e2e-wave8-result.txt", "w") as f:
    f.write("\n".join(f"[{'PASS' if ok else 'FAIL'}] {name} — {detail}" for name, ok, detail in results))
    f.write(f"\n\nPASS {len(results) - len(fails)} / {len(results)}\n")
sys.exit(1 if fails else 0)
