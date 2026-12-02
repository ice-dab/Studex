# QA VERIFIER wave7 — edge-case suite (independen dari skrip builder).
# RUN_ID=1782240a-481d-43ba-b8b1-274a9bda1cf7
# Backend uvicorn sendiri port 8213 (DB sqlite + workspace dir terpisah, extractive mode).
# UI dev Next port 3115, NEXT_DIST_DIR=.next-qa315w7 (semua request difetch via proxy ke 8213).
# Jalankan: /usr/local/bin/python3 scripts/qa-shots/wave7-qa-edge.py
import atexit
import json
import os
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

BASE = "http://127.0.0.1:8213"
PORT = 3115
UI = f"http://localhost:{PORT}"
REPO = Path(__file__).resolve().parents[2]
SHOTS = REPO / ".lead" / "wave7" / "shots"
SHOTS.mkdir(parents=True, exist_ok=True)
SCRATCH = Path(os.environ.get("TMPDIR", "/tmp")) / "wave7-qa-edge.log"
CHROME = (
    "/Users/khalisalfaruq/Library/Caches/ms-playwright/chromium-1234/chrome-mac-arm64/"
    "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"
)

QA_A = f"qa_w7edge_a_{uuid.uuid4().hex[:8]}@test.local"
QA_B = f"qa_w7edge_b_{uuid.uuid4().hex[:8]}@test.local"
QA_PASS = "Passw0rd!123"

MD_A = (
    "# Fotosintesis QA\n\nKlorofil menangkap foton. Kode unik tahap satu QAEDGE-ALPHA.\n\n"
    "Siklus Calvin di stroma, rubisco mengikat CO2. Kode unik tahap dua QAEDGE-BRAVO.\n"
)

results = []


def record(name, ok, detail=""):
    results.append((name, bool(ok), str(detail)))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} — {detail}", flush=True)


def api(path, method="GET", token=None, json_body=None, data=None, headers=None):
    body = data
    hdrs = dict(headers or {})
    if json_body is not None:
        body = json.dumps(json_body).encode()
        hdrs["Content-Type"] = "application/json"
    if token:
        hdrs["Authorization"] = f"Bearer {token}"
    r = urllib.request.Request(BASE + path, data=body, method=method, headers=hdrs)
    try:
        with urllib.request.urlopen(r, timeout=180) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def jload(raw):
    try:
        return json.loads(raw)
    except Exception:
        return {}


# ===== 0. backend QA sendiri (kode wave7 di disk, port 8213, DB terpisah) =====
BACKEND_DIR = REPO / "backend"
DB_PATH = Path(os.environ.get("TMPDIR", "/tmp")) / f"wave7-edge-{uuid.uuid4().hex[:8]}.db"
WS_DIR = Path(os.environ.get("TMPDIR", "/tmp")) / f"wave7-edge-ws-{uuid.uuid4().hex[:8]}"
benv = dict(os.environ)
benv["DATABASE_URL"] = f"sqlite:///{DB_PATH}"
benv["STUDX_WORKSPACE_DIR"] = str(WS_DIR)
benv["STUDX_CLEANUP_DISABLED"] = "1"
benv["RESEARCH_LLM_PROVIDER"] = "extractive"
backend = subprocess.Popen(
    [str(BACKEND_DIR / ".venv/bin/uvicorn"), "app.main:app", "--host", "127.0.0.1", "--port", "8213"],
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
record("0 backend QA edge (8213, DB terpisah) ready", ready, f"{BASE}/api/health")


def signup(email):
    st, body = api("/api/auth/signup", "POST", json_body={
        "email": email, "password": QA_PASS, "display_name": "QA Edge",
    })
    tok = jload(body).get("token") if st == 201 else None
    record(f"0 signup {email.rsplit('@',1)[0].split('_',0)[0] or email}"[:0] or f"0 signup {email[:18]}…", tok is not None, f"http={st}")
    return tok


def get_wid(tok):
    st, bw = api("/api/workspaces", token=tok)
    if st != 200:
        return None
    w = jload(bw).get("workspaces") or []
    return w[0]["id"] if w else None


def wait_pid(tok, wid, timeout_s=20):
    for _ in range(timeout_s):
        st, bp = api(f"/api/workspaces/{wid}/projects", token=tok)
        projs = jload(bp).get("projects", []) if st == 200 else []
        if projs:
            return projs[0]["id"]
        time.sleep(1)
    return None


def wait_file_listed(tok, pid, fname, timeout_s=10):
    for _ in range(timeout_s):
        st, bp = api(f"/api/workspaces/{WID_A}/projects/{pid}", token=tok)
        docs = jload(bp).get("documents", []) if st == 200 else []
        if any(d.get("name") == fname for d in docs):
            return True
        time.sleep(1)
    return False


def upload_md(tok, wid, pid, fname="edge.md"):
    boundary = "----qaedge" + uuid.uuid4().hex
    part = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{fname}"\r\n'
        f"Content-Type: text/markdown\r\n\r\n"
    ).encode() + MD_A.encode() + f"\r\n--{boundary}--\r\n".encode()
    st, body = api(
        f"/api/workspaces/{wid}/projects/{pid}/upload", "POST", token=tok,
        data=part, headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    return st, jload(body)


TOK_A = TOK_B = None
if ready:
    TOK_A = signup(QA_A)
    TOK_B = signup(QA_B)

WID_A = WID_B = PID_A = None
FID_A = FID_A2 = SID2 = None

if ready and TOK_A and TOK_B:
    WID_A = get_wid(TOK_A)
    WID_B = get_wid(TOK_B)
    record("0 setup: workspace default A & B", WID_A is not None and WID_B is not None,
           f"widA={WID_A} widB={WID_B}")

if WID_A and WID_B:
    # ===== 1. cross-user isolation (404, bukan 403) =====
    st, _ = api(f"/api/workspaces/{WID_B}", "PATCH", token=TOK_A, json_body={"name": "hack"})
    record("1A cross-user PATCH workspace → 404", st == 404, f"http={st}")

    # B membuat project dulu
    st, bp = api(f"/api/workspaces/{WID_B}/projects", "POST", token=TOK_B, json_body={"name": "Proj B"})
    PID_B = jload(bp).get("id") if st == 201 else None
    st, _ = api(f"/api/workspaces/{WID_B}/projects/{PID_B}", "GET", token=TOK_A)
    record("1B cross-user GET project detail → 404", st == 404, f"http={st}")

    st, _ = api(f"/api/workspaces/{WID_B}/projects/{PID_B}", "PATCH", token=TOK_A, json_body={"name": "x"})
    record("1C cross-user PATCH project → 404", st == 404, f"http={st}")

    st, _ = api(f"/api/workspaces/{WID_B}/projects/{PID_B}", "DELETE", token=TOK_A)
    record("1D cross-user DELETE project → 404", st == 404, f"http={st}")

    st, _ = api(f"/api/workspaces/{WID_B}/ask", "POST", token=TOK_A,
                json_body={"question": "isi?"})
    record("1E cross-user ask workspace B (user A) → 404", st == 404, f"http={st}")

    st, _ = api(f"/api/workspaces/{WID_B}/projects/{PID_B}/ask", "POST", token=TOK_A,
                json_body={"question": "isi?"})
    record("1F cross-user ask project B (user A) → 404", st == 404, f"http={st}")

    # A buat project + session, cek cross-user GET session
    st, bp = api(f"/api/workspaces/{WID_A}/projects", "POST", token=TOK_A, json_body={"name": "Edge QA A"})
    PID_A = jload(bp).get("id") if st == 201 else None
    if PID_A:
        WID_A, PID_A = WID_A, PID_A
        st, _ = api(f"/api/workspaces/{WID_A}/projects/{PID_A}", "PATCH", token=TOK_A,
                    json_body={"name": "Edge QA A renamed pre"})
        # upload md untuk scope dokumen
        stu, upb = upload_md(TOK_A, WID_A, PID_A, "edge-a.md")
        record("1G setup upload .md ke project A", stu == 201, f"http={stu}")
        FID_A = upb.get("file_id") if stu == 201 else None
        wait_file_listed(TOK_A, PID_A, "edge-a.md")
        # ask project → session
        stq, bq = api(f"/api/workspaces/{WID_A}/projects/{PID_A}/ask", "POST", token=TOK_A,
                      json_body={"question": "Kode unik tahap satu?"})
        SID_A = jload(bq).get("session_id") if stq == 200 else None
        record("1G setup ask project A → session", stq == 200, f"http={stq}")
        if SID_A:
            st, _ = api(f"/api/ask/sessions/{SID_A}", token=TOK_B)
            record("1H cross-user GET ask session (B baca session A) → 404", st == 404, f"http={st}")

    # ===== 2. ask workspace tanpa dokumen → 400 =====
    st, b = api(f"/api/workspaces/{WID_A}/ask", "POST", token=TOK_A, json_body={"question": "test?"})
    d = jload(b)
    record("2A ask workspace dengan dokumen → 200", st == 200, f"http={st}")  # sanity kontrol
    # workspace B TANPA dokumen
    st, b = api(f"/api/workspaces/{WID_B}/ask", "POST", token=TOK_B, json_body={"question": "test?"})
    d = jload(b)
    record("2B ask workspace TANPA dokumen → 400 (bukan 500)", st == 400 and "No documents" in str(d.get("detail", "")),
           f"http={st} detail={d.get('detail')}")
    st, b = api(f"/api/workspaces/{WID_B}/projects/{PID_B}/ask", "POST", token=TOK_B, json_body={"question": "test?"})
    d = jload(b)
    record("2C ask project TANPA dokumen → 400 (bukan 500)", st == 400 and "No documents" in str(d.get("detail", "")),
           f"http={st} detail={d.get('detail')}")

    # ===== 3. attach file user lain ke project → 404 =====
    if FID_A and PID_B:
        st, b = api(f"/api/workspaces/{WID_B}/projects/{PID_B}/documents", "POST", token=TOK_B,
                    json_body={"file_id": FID_A})
        d = jload(b)
        record("3A attach file milik A ke project B → 404", st == 404, f"http={st} detail={d.get('detail')}")

    # ===== 4. detach vs purge =====
    if FID_A:
        st, _ = api(f"/api/workspaces/{WID_A}/projects/{PID_A}/documents/{FID_A}", "DELETE", token=TOK_A)
        stf, bf = api("/api/files", token=TOK_A)
        still = any(f.get("id") == FID_A for f in (jload(bf).get("files") or []))
        record("4A detach (tanpa purge) → file MASIH ada di GET /api/files", st == 200 and still,
               f"detach http={st}, file_ada={still}")

        # attach ulang lalu purge
        st, _ = api(f"/api/workspaces/{WID_A}/projects/{PID_A}/documents", "POST", token=TOK_A,
                    json_body={"file_id": FID_A})
        record("4B re-attach file setelah detach → 201", st == 201, f"http={st}")
        st, b = api(f"/api/workspaces/{WID_A}/projects/{PID_A}/documents/{FID_A}?purge=true", "DELETE", token=TOK_A)
        d = jload(b)
        stf, bf = api("/api/files", token=TOK_A)
        gone = not any(f.get("id") == FID_A for f in (jload(bf).get("files") or []))
        record("4C detach purge=true → file HILANG dari GET /api/files", st == 200 and d.get("purged") is True and gone,
               f"http={st} purged={d.get('purged')} file_hilang={gone}")

    # ===== 5. rename project + session lama tetap render =====
    if PID_A:
        # upload file lagi (yang lama dipurge)
        stu, upb = upload_md(TOK_A, WID_A, PID_A, "edge-b.md")
        FID_A2 = upb.get("file_id") if stu == 201 else None
        wait_file_listed(TOK_A, PID_A, "edge-b.md")
        stq, bq = api(f"/api/workspaces/{WID_A}/projects/{PID_A}/ask", "POST", token=TOK_A,
                      json_body={"question": "Kode unik tahap dua?"})
        SID2 = jload(bq).get("session_id") if stq == 200 else None
        st, b = api(f"/api/workspaces/{WID_A}/projects/{PID_A}", "PATCH", token=TOK_A,
                    json_body={"name": "Edge QA A RENAMED"})
        d = jload(b)
        proj = d.get("project", d)
        record("5A rename project → GET detail nama baru", st == 200 and proj.get("name") == "Edge QA A RENAMED",
               f"http={st} name={proj.get('name')}")
        if SID2:
            st, b = api(f"/api/ask/sessions/{SID2}", token=TOK_A)
            d = jload(b)
            ok = st == 200 and any("QAEDGE" in str(r.get("answer", "")) for r in d.get("results", []))
            record("5B session lama (pre-rename) tetap render via GET session", ok, f"http={st}")

    # ===== 6. DELETE project → sessions hilang, file tetap =====
    if PID_A:
        st, bs = api(f"/api/workspaces/{WID_A}/projects/{PID_A}/ask/sessions", token=TOK_A)
        n_before = len(jload(bs).get("sessions", []))
        fid_check = FID_A2 or FID_A
        st, _ = api(f"/api/workspaces/{WID_A}/projects/{PID_A}", "DELETE", token=TOK_A)
        st2, bs2 = api(f"/api/workspaces/{WID_A}/projects/{PID_A}/ask/sessions", token=TOK_A)
        n_after = len(jload(bs2).get("sessions", [])) if st2 == 200 else -1
        stf, bf = api("/api/files", token=TOK_A)
        file_ada = any(f.get("id") == fid_check for f in (jload(bf).get("files") or [])) if fid_check else False
        record("6A DELETE project → sessions project hilang (404/0)", st == 200 and (st2 == 404 or n_after == 0),
               f"del http={st}, sessions_after={n_after} (http {st2}), before={n_before}")
        record("6B DELETE project → file tetap di library", st == 200 and file_ada,
               f"file_ada={file_ada} (fid={fid_check})")
        # sessions scope project memang 404 setelah project hilang; cek session global juga
        if SID2:
            stg, _ = api(f"/api/ask/sessions/{SID2}", token=TOK_A)
            record("6C session detail (scope project terhapus) → 404", stg == 404, f"http={stg}")

    # ===== 7. upload tipe ditolak =====
    if WID_A:
        # buat project baru utk upload test
        st, bp = api(f"/api/workspaces/{WID_A}/projects", "POST", token=TOK_A, json_body={"name": "Upload T"})
        PID_U = jload(bp).get("id") if st == 201 else None
        if PID_U:
            boundary = "----qaedge" + uuid.uuid4().hex
            exe = b"\x4d\x5a\x90\x00" + b"A" * 64  # header MZ
            part = (
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="file"; filename="evil.exe"\r\n'
                f"Content-Type: application/octet-stream\r\n\r\n"
            ).encode() + exe + f"\r\n--{boundary}--\r\n".encode()
            st, b = api(f"/api/workspaces/{WID_A}/projects/{PID_U}/upload", "POST", token=TOK_A,
                        data=part, headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
            record("7A upload .exe ditolak → 400", st == 400, f"http={st} body={b[:120]!r}")

            html = b"<html><body><script>alert(1)</script></body></html>"
            part = (
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="file"; filename="evil.html"\r\n'
                f"Content-Type: text/html\r\n\r\n"
            ).encode() + html + f"\r\n--{boundary}--\r\n".encode()
            st, b = api(f"/api/workspaces/{WID_A}/projects/{PID_U}/upload", "POST", token=TOK_A,
                        data=part, headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
            record("7B upload .html ditolak → 400", st == 400, f"http={st} body={b[:120]!r}")
            api(f"/api/workspaces/{WID_A}/projects/{PID_U}", "DELETE", token=TOK_A)

    # ===== 8. session reuse: ask kedua session_id sama → result_count 2 =====
    if WID_A:
        st, bp = api(f"/api/workspaces/{WID_A}/projects", "POST", token=TOK_A, json_body={"name": "Reuse S"})
        PID_R = jload(bp).get("id") if st == 201 else None
        if PID_R:
            stu, upb = upload_md(TOK_A, WID_A, PID_R, "edge-r.md")
            wait_file_listed(TOK_A, PID_R, "edge-r.md")
            st1, b1 = api(f"/api/workspaces/{WID_A}/projects/{PID_R}/ask", "POST", token=TOK_A,
                          json_body={"question": "Kode unik tahap satu?"})
            sid = jload(b1).get("session_id") if st1 == 200 else None
            st2, b2 = api(f"/api/workspaces/{WID_A}/projects/{PID_R}/ask", "POST", token=TOK_A,
                          json_body={"question": "Kode unik tahap dua?", "session_id": sid})
            sts, bsn = api(f"/api/workspaces/{WID_A}/projects/{PID_R}/ask/sessions", token=TOK_A)
            sessions = jload(bsn).get("sessions", [])
            rc = next((s.get("result_count") for s in sessions if s.get("id") == sid), None)
            record("8A ask kedua dengan session_id sama → result_count=2",
                   st1 == 200 and st2 == 200 and jload(b2).get("session_id") == sid and rc == 2,
                   f"http1={st1} http2={st2} sid_sama={jload(b2).get('session_id') == sid} result_count={rc}")
            # session reuse lintas scope → 404 (bonus)
            st3, _ = api(f"/api/workspaces/{WID_A}/ask", "POST", token=TOK_A,
                         json_body={"question": "q", "session_id": sid})
            record("8B session project dipakai di mode workspace → 404 (scope mismatch)", st3 == 404, f"http={st3}")

# ===== 9. smoke visual desktop 1280 (UI 3115) =====
DIST = str(REPO / ".next-qa315w7")
if Path(DIST).exists():
    shutil.rmtree(DIST, ignore_errors=True)
env = dict(os.environ)
env["NEXT_DIST_DIR"] = ".next-qa315w7"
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


def wait_dev_ready(timeout_s=120):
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
record("9 dev server QA 3115 (distDir terpisah) ready", dev_ready, f"{UI}/login")

if dev_ready and TOK_A:
    # data visual: workspace A + project + dokumen + 1 session
    st, bp = api(f"/api/workspaces/{WID_A}/projects", "POST", token=TOK_A, json_body={"name": "Visual Shot P"})
    PID_V = jload(bp).get("id") if st == 201 else wait_pid(TOK_A, WID_A)
    if PID_V:
        stu, upb = upload_md(TOK_A, WID_A, PID_V, "edge-visual.md")
        wait_file_listed(TOK_A, PID_V, "edge-visual.md")
        api(f"/api/workspaces/{WID_A}/projects/{PID_V}/ask", "POST", token=TOK_A,
            json_body={"question": "Kode unik tahap satu fotosintesis?"})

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

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME)
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        attach_proxy(page)
        page.add_init_script(f"window.localStorage.setItem('studex-token', '{TOK_A}')")
        try:
            page.goto(f"{UI}/workspace", wait_until="domcontentloaded")
            page.wait_for_selector("text=My Workspace", timeout=30000)
            page.screenshot(path=str(SHOTS / "qa-w7-workspace-1280.png"), full_page=True)
            record("9A shot /workspace 1280", True, "qa-w7-workspace-1280.png")

            page.goto(f"{UI}/workspace/{WID_A}", wait_until="domcontentloaded")
            page.wait_for_selector("text=Visual Shot P", timeout=30000)
            page.screenshot(path=str(SHOTS / "qa-w7-workspace-detail-1280.png"), full_page=True)
            record("9B shot /workspace/[id] 1280", True, "qa-w7-workspace-detail-1280.png")

            page.goto(f"{UI}/workspace/{WID_A}/project/{PID_V}", wait_until="domcontentloaded")
            page.wait_for_selector("text=Visual Shot P", timeout=30000)
            page.wait_for_selector("text=edge-visual.md", timeout=30000)
            page.screenshot(path=str(SHOTS / "qa-w7-project-1280.png"), full_page=True)
            record("9C shot /workspace/[id]/project/[pid] 1280", True, "qa-w7-project-1280.png")
        except Exception as e:
            import traceback
            traceback.print_exc()
            for n in ("9A shot /workspace 1280", "9B shot /workspace/[id] 1280", "9C shot /workspace/[id]/project/[pid] 1280"):
                if not any(n == x for x, _, _ in results):
                    record(n, False, repr(e)[:200])
        ctx.close()
        browser.close()
    kill_dev()
else:
    if TOK_A:
        record("9 visual smoke skipped — dev 3115 gagal start", False, "see log")
    kill_dev()

kill_backend()

n_pass = sum(1 for _, o, _ in results if o)
print(f"\nSUMMARY: {n_pass}/{len(results)} PASS")
print("SHOTS:", str(SHOTS))
sys.exit(0 if n_pass == len(results) else 1)
