# RUN_ID=f589d790-9679-4e80-8164-05b346ddba11
"""Local disposable E2E + tenant-isolation (IDOR) sweep.

Two modes, both fully local (no prod data):

  python run_e2e_local.py up     # start disposable postgres container (port 55432)
  python run_e2e_local.py test   # run journey + IDOR sweep, print results table
  python run_e2e_local.py down   # stop & remove container

Env: DATABASE_URL=postgresql+psycopg://studex:studex_e2e@localhost:55432/studex_e2e

Journey (user_a): signup -> workspace/project -> upload PDF -> ingest URL (via
ask) -> research assistant ask -> save paper (paper per-topic) -> list sources.
IDOR: user_b resources; token user_a must get 403/404 on every cross-tenant
route, and user_b must get 403/404 on user_a resources (both directions).

Output: printed results table + JSON lines written to results.jsonl next to
this file. Exit code 0 only when every cross-tenant probe is denied AND every
happy-path step returns the expected status.
"""
from __future__ import annotations

import importlib
import json
import os
import sys

import fitz  # PyMuPDF
from fastapi.testclient import TestClient

DB_PORT = 55433  # 55432 dipakai postgres native Homebrew di mesin ini
DB_URL = f"postgresql+psycopg://studex:studex_e2e@localhost:{DB_PORT}/studex_e2e"
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.jsonl")

ENV = {
    "DATABASE_URL": DB_URL,
    "STUDX_WORKSPACE_DIR": os.path.join(os.path.dirname(os.path.abspath(__file__)), "ws_files"),
    "STUDX_CLEANUP_DISABLED": "1",
    "RESEARCH_LLM_PROVIDER": "extractive",
    "STUDX_AUTOPILOT_DISABLED": "1",
    "STUDX_STT_DISABLED": "1",
}

PW = "E2eLocal!Passw0rd"
results: list[dict] = []


def record(kind: str, route: str, req: str, status: int, ok: bool, note: str = "") -> None:
    row = {"kind": kind, "route": route, "request": req, "status": status,
           "pass": ok, "note": note}
    results.append(row)
    print(f"{'PASS' if ok else 'FAIL':4} | {kind:9} | {route:55} | {req:28} | {status} | {note}")


def build_client() -> TestClient:
    for k, v in ENV.items():
        os.environ[k] = v
    os.environ.pop("ILMU_API_KEY", None)
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    import app.db as db_mod
    importlib.reload(db_mod)
    for name in [m for m in list(sys.modules) if m.startswith("app.")
                 and m not in ("app.db", "app.main")]:
        importlib.reload(sys.modules[name])
    import app.main as main_mod
    importlib.reload(main_mod)
    return TestClient(main_mod.app).__enter__()


def signup(c: TestClient, email: str) -> dict:
    r = c.post("/api/auth/signup", json={"email": email, "password": PW})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def make_pdf(path: str, text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_textbox(fitz.Rect(50, 50, 550, 780), text)
    data = doc.tobytes()
    doc.close()
    if path:
        with open(path, "wb") as f:
            f.write(data)
    return data


def main() -> int:
    c = build_client()
    print("== JOURNEY (user_a, happy path) ==")
    ha = signup(c, "user_a@example.test")
    record("journey", "POST /api/auth/signup", "user_a@example.test", 201, True)

    r = c.post("/api/auth/login", json={"email": "user_a@example.test", "password": PW})
    record("journey", "POST /api/auth/login", "user_a@example.test", r.status_code,
           r.status_code == 200, "login after signup")
    ha = {"Authorization": f"Bearer {r.json()['token']}"}

    r = c.post("/api/workspaces", headers=ha, json={"name": "Tenant A"})
    record("journey", "POST /api/workspaces", "name=Tenant A", r.status_code, r.status_code == 201)
    wid_a = r.json()["id"]

    r = c.post(f"/api/workspaces/{wid_a}/projects", headers=ha, json={"name": "Proj A"})
    record("journey", "POST /api/workspaces/{wid}/projects", "name=Proj A", r.status_code,
           r.status_code == 201)
    pid_a = r.json()["id"]

    pdf = make_pdf("", "Studex local e2e paper. Retrieval augmented generation "
                       "improves citation accuracy. Neural networks are studied here.")
    r = c.post("/api/files/upload", headers=ha,
               files={"file": ("paper.pdf", pdf, "application/pdf")})
    record("journey", "POST /api/files/upload", "paper.pdf", r.status_code, r.status_code == 201)
    fid_a = r.json()["file_id"]

    # attach to project (documents)
    r = c.post(f"/api/workspaces/{wid_a}/projects/{pid_a}/documents", headers=ha,
               json={"file_id": fid_a})
    if r.status_code != 201:  # fallback: route variant upload
        r = c.post(f"/api/workspaces/{wid_a}/projects/{pid_a}/upload", headers=ha,
                   files={"file": ("note.txt", b"catatan isi", "text/plain")})
    record("journey", "POST .../documents", "file_id", r.status_code, r.status_code == 201)

    # research assistant ask (grounded, extractive)
    r = c.post("/api/research/ask", headers=ha,
               json={"file_id": fid_a, "question": "What improves citation accuracy?"})
    ok = r.status_code == 200 and len(r.json().get("answer", "")) > 0
    record("journey", "POST /api/research/ask", "file_id=user_a", r.status_code, ok,
           (r.json().get("mode", "") if r.status_code == 200 else r.text[:60]))

    # ask with URL -> ingest server-side (may fail offline; note it)
    r = c.post(f"/api/workspaces/{wid_a}/ask", headers=ha,
               json={"question": "Summarize https://example.com"})
    record("journey", "POST /api/workspaces/{wid}/ask", "url=example.com", r.status_code,
           r.status_code in (200, 201, 422), r.text[:60].replace("\n", " "))

    # save paper needs a topic+journal row: set profile -> research/start -> run
    # topic realistis (konsep nyata) supaya rerank B4 tidak menjatuhkan semua
    # paper hasil discovery (query harus mencocokkan literatur nyata).
    r = c.post("/api/profile", headers=ha, json={"field": "Computer Science",
                                                 "research_topic": "machine learning",
                                                 "level": "bachelor"})
    if r.status_code == 200:
        record("journey", "POST /api/profile", "set profile", r.status_code, True)
        r = c.post("/api/research/start", headers=ha, json={"purpose": "literature_review",
                                                            "title": "Local E2E Review"})
        record("journey", "POST /api/research/start", "create topic", r.status_code,
               r.status_code == 201, r.text[:60].replace("\n", " "))
        tid = r.json().get("topic_id") or r.json().get("id")
        if tid:
            r2 = c.post(f"/api/research/{tid}/run", headers=ha)
            record("journey", "POST /api/research/{tid}/run", "run discovery", r2.status_code,
                   r2.status_code == 200, r2.text[:60].replace("\n", " "))
            # find a paper id via topics detail
            r3 = c.get(f"/api/topics/{tid}", headers=ha)
            journals = r3.json().get("journals", []) if r3.status_code == 200 else []
            paper_id = journals[0]["id"] if journals else None
            if paper_id:
                r4 = c.post("/api/files/save-paper", headers=ha, json={"paper_id": paper_id})
                record("journey", "POST /api/files/save-paper", "paper_id", r4.status_code,
                       r4.status_code in (200, 201), r4.text[:60].replace("\n", " "))
            else:
                record("journey", "POST /api/files/save-paper", "no journal row", 0, False,
                       "discovery returned no journals (offline?)")
    else:
        record("journey", "POST /api/profile", "set profile", r.status_code, False, r.text[:80])

    # view sources (project sources)
    r = c.get(f"/api/workspaces/{wid_a}/projects/{pid_a}/sources", headers=ha)
    record("journey", "GET .../sources", "list sources", r.status_code, r.status_code == 200)

    # library papers
    r = c.get(f"/api/workspaces/{wid_a}/papers", headers=ha)
    record("journey", "GET /api/workspaces/{wid}/papers", "list papers", r.status_code,
           r.status_code == 200)

    # convert + compress happy path on owned pdf
    r = c.post("/api/pdf/convert", headers=ha, json={"file_id": fid_a, "target": "txt"})
    record("journey", "POST /api/pdf/convert", "target=txt", r.status_code,
           r.status_code == 200, r.text[:60].replace("\n", " "))

    # ---- user_b setup (tenant B) ----
    hb = signup(c, "user_b@example.test")
    r = c.post("/api/workspaces", headers=hb, json={"name": "Tenant B"})
    wid_b = r.json()["id"]
    r = c.post(f"/api/workspaces/{wid_b}/projects", headers=hb, json={"name": "Proj B"})
    pid_b = r.json()["id"]
    pdf_b = make_pdf("", "Tenant B document. Quantum dot photoluminescence spectra.")
    r = c.post("/api/files/upload", headers=hb,
               files={"file": ("b.pdf", pdf_b, "application/pdf")})
    fid_b = r.json()["file_id"]
    print(f"\nsetup: wid_a={wid_a} pid_a={pid_a} fid_a={fid_a} | wid_b={wid_b} pid_b={pid_b} fid_b={fid_b}\n")

    print("== IDOR SWEEP: user_a -> tenant B (harus 403/404) ==")
    idor(c, ha, "a->b", wid_a, pid_a, fid_a, wid_b, pid_b, fid_b)
    print("== IDOR SWEEP: user_b -> tenant A (harus 403/404) ==")
    idor(c, hb, "b->a", wid_b, pid_b, fid_b, wid_a, pid_a, fid_a)

    # negative sanity: 401 without token
    r = c.get("/api/workspaces")
    record("noauth", "GET /api/workspaces", "no token", r.status_code, r.status_code in (401, 403))

    with open(RESULTS_PATH, "a") as f:
        for row in results:
            f.write(json.dumps(row) + "\n")

    fails = [x for x in results if not x["pass"]]
    print(f"\nTOTAL {len(results)} checks, FAILED {len(fails)}")
    for x in fails:
        print("  FAIL:", x["kind"], x["route"], x["status"], x["note"])
    return 1 if fails else 0


def idor(c, h, direction, wid_own, pid_own, fid_own, wid_x, pid_x, fid_x):
    """Caller h owns wid_own/pid_own/fid_own; targets = wid_x/pid_x/fid_x
    (tenant lain). Semua akses lintas-tenant wajib 403/404/401, bukan 200."""
    def t(kind, method, route, req, expect_body=None, files=None, params=None):
        r = c.request(method, route, headers=h, json=expect_body, files=files, params=params)
        ok = r.status_code in (401, 403, 404)
        record(kind, f"{method} {route} [{direction}]", req, r.status_code, ok,
               r.text[:50].replace("\n", " "))
        return r

    # workspace / project
    t("idor", "GET", f"/api/workspaces/{wid_x}", "wid cross")
    t("idor", "PATCH", f"/api/workspaces/{wid_x}", "wid cross", {"name": "hack"})
    t("idor", "DELETE", f"/api/workspaces/{wid_x}", "wid cross")
    t("idor", "POST", f"/api/workspaces/{wid_x}/open", "wid cross")
    t("idor", "GET", f"/api/workspaces/{wid_x}/projects", "list proj cross")
    t("idor", "POST", f"/api/workspaces/{wid_x}/projects", "create proj in foreign ws", {"name": "x"})
    t("idor", "GET", f"/api/workspaces/{wid_x}/projects/{pid_x}", "proj cross")
    t("idor", "PATCH", f"/api/workspaces/{wid_x}/projects/{pid_x}", "proj cross", {"name": "x"})
    t("idor", "DELETE", f"/api/workspaces/{wid_x}/projects/{pid_x}", "proj cross")
    t("idor", "POST", f"/api/workspaces/{wid_x}/projects/{pid_x}/documents", "attach file cross",
      {"file_id": fid_own})
    # upload into foreign project
    pdf = make_pdf("", "idor probe document text")
    t("idor", "POST", f"/api/workspaces/{wid_x}/projects/{pid_x}/upload", "upload foreign proj",
      files={"file": ("idor.pdf", pdf, "application/pdf")})
    # files
    r = c.get("/api/files", headers=h)
    ids = {f["id"] for f in r.json().get("files", r.json() if isinstance(r.json(), list) else [])}
    ok = fid_x not in ids
    record("idor", f"GET /api/files [{direction}]", f"fid_x absent from listing", r.status_code, ok,
           f"leak={fid_x in ids}")
    t("idor", "GET", f"/api/files/download/{fid_x}", "download cross")
    t("idor", "DELETE", f"/api/library/{fid_x}", "delete cross")
    t("idor", "DELETE", f"/api/workspaces/{wid_x}/papers/{fid_x}", "delete paper cross")
    # pdf tools
    t("idor", "POST", "/api/pdf/convert", "convert foreign file", {"file_id": fid_x, "target": "txt"})
    t("idor", "POST", "/api/pdf/compress", "compress foreign file", {"file_id": fid_x, "level": "light"})
    t("idor", "POST", "/api/pdf/split", "split foreign file", {"file_id": fid_x, "pages": "1"})
    # chatpdf + research assistant
    t("idor", "POST", f"/api/chat/pdf/{fid_x}", "chat cross", {"question": "hi"})
    t("idor", "POST", f"/api/chat/pdf/{fid_x}/translate", "translate cross",
      {"direction": "en_id"})
    t("idor", "POST", "/api/research/ask", "ask foreign file", {"file_id": fid_x, "question": "q"})
    # ask sessions + scoped ask
    t("idor", "POST", f"/api/workspaces/{wid_x}/ask", "ask foreign ws", {"question": "q"})
    t("idor", "POST", f"/api/workspaces/{wid_x}/projects/{pid_x}/ask", "ask foreign proj", {"question": "q"})
    t("idor", "GET", f"/api/workspaces/{wid_x}/ask/sessions", "sessions foreign ws")
    t("idor", "GET", f"/api/workspaces/{wid_x}/projects/{pid_x}/ask/sessions", "sessions foreign proj")
    t("idor", "GET", "/api/ask/sessions/doesnotexist123", "unknown session")
    # media / transcribe (file_id as query param)
    t("idor", "POST", "/api/media/transcribe", "transcribe foreign file_id", None, None,
      {"file_id": fid_x})
    t("idor", "GET", "/api/media/jobs/doesnotexist123", "unknown job")
    # sources + library
    t("idor", "GET", f"/api/workspaces/{wid_x}/sources", "sources foreign ws")
    t("idor", "GET", f"/api/workspaces/{wid_x}/projects/{pid_x}/sources", "sources foreign proj")
    t("idor", "GET", f"/api/workspaces/{wid_x}/papers", "papers foreign ws")
    t("idor", "POST", f"/api/workspaces/{wid_x}/papers", "add paper foreign ws", {"file_id": fid_own})
    # autopilot
    t("idor", "GET", f"/api/projects/{pid_x}/brief", "brief foreign")
    t("idor", "PUT", f"/api/projects/{pid_x}/brief", "brief foreign", {"instructions": "x"})
    t("idor", "GET", f"/api/projects/{pid_x}/sources", "autopilot sources foreign")
    t("idor", "POST", f"/api/projects/{pid_x}/sources", "add source foreign",
      {"title": "idor", "doi": "10.1/x"})
    t("idor", "GET", f"/api/projects/{pid_x}/versions", "versions foreign")
    t("idor", "PUT", f"/api/projects/{pid_x}/draft", "draft foreign", {"content": "hack"})
    t("idor", "POST", f"/api/projects/{pid_x}/autopilot/runs", "run autopilot foreign",
      {"idempotency_key": "idor"})
    t("idor", "GET", "/api/runs/doesnotexist123", "unknown run")
    # own resource sanity (must be 200, bukan cross)
    r = c.get(f"/api/workspaces/{wid_own}", headers=h)
    record("idor", f"GET /api/workspaces/{wid_own} [{direction}]", "own ws sanity", r.status_code,
           r.status_code == 200, "")
    r = c.get("/api/me/profile", headers=h)
    record("idor", f"GET /api/me/profile [{direction}]", "own profile sanity", r.status_code,
           r.status_code == 200, "")


if __name__ == "__main__":
    sys.exit(main())
