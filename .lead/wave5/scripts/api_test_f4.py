#!/usr/bin/env python3
"""F4 API test — black-box against live backend 127.0.0.1:8210.

Paket: kontrak, error mapping, isolasi 2 akun, perf kasar, no-spending, 20 ask.
Output: JSON results -> stdout + .lead/wave5/scripts/api_test_f4_results.json
"""
import json
import time
import uuid
import httpx

BASE = "http://127.0.0.1:8210"
RUN_TAG = uuid.uuid4().hex[:8]
results = []


def record(case, req, status, body, note="", t=0.0):
    results.append({
        "case": case, "method": req.get("method"), "endpoint": req.get("url"),
        "status": status, "body": (body if len(json.dumps(body)) < 900 else str(body)[:900]),
        "latency_s": round(t, 3), "note": note,
    })
    print(f"[{status}] {case} ({t:.2f}s) {note}")


def signup(client, tag):
    email = f"qa-{RUN_TAG}-{tag}@apitest.local"
    r = client.post("/api/auth/signup", json={"email": email, "password": "QaPassw0rd!123", "name": f"QA {tag}"})
    if r.status_code != 201:
        # maybe exists -> login instead
        r = client.post("/api/auth/login", json={"email": email, "password": "QaPassw0rd!123"})
    tok = r.json()["token"]
    return {"Authorization": f"Bearer {tok}"}, email, tok


def upload(client, hdr, name, content, ctype="text/markdown"):
    r = client.post("/api/files/upload", files={"file": (name, content, ctype)}, headers=hdr)
    return r


DOC = "# Research Doc\n\n" + "\n\n".join(
    f"## Section {i}\n\nQUINOX{tag} marker content for section {i}. "
    f"ZEBRA{tag} methodology paragraph {i} discusses sampling bias and confounders "
    f"with quantitative effect sizes across {i} cohorts."
    for i, tag in [(i, chr(97 + i % 26)) for i in range(50)]
)

SECRET_B = "TOPSECRETLEAKMARKER-" + RUN_TAG + "-B"

with httpx.Client(base_url=BASE, timeout=90) as c:
    # ---------- setup accounts ----------
    ha, emailA, tokA = signup(c, "a")
    hb, emailB, tokB = signup(c, "b")
    record("setup accounts", {"method": "POST", "url": "/api/auth/signup x2"}, 201,
           {"emailA": emailA, "emailB": emailB}, "both accounts created")

    # ---------- P1 kontrak happy path ----------
    r = upload(c, ha, "doc-a.md", DOC)
    record("P1 upload md", {"method": "POST", "url": "/api/files/upload"}, r.status_code, r.json(), "user A")
    fidA = r.json()["file_id"]

    r = c.post("/api/research/ask", json={"file_id": fidA, "question": "What does the methodology discuss?"}, headers=ha)
    j = r.json()
    schema_ok = (
        set(j) >= {"answer", "mode", "citations"}
        and isinstance(j["answer"], str) and isinstance(j["mode"], str)
        and isinstance(j["citations"], list)
        and all(set(cit) >= {"page", "snippet", "segment_index"} for cit in j["citations"])
    )
    record("P1 ask happy path", {"method": "POST", "url": "/api/research/ask"}, r.status_code, j,
           f"schema_ok={schema_ok} mode={j.get('mode')} n_cit={len(j.get('citations', []))}")

    # download round-trip
    r = c.get(f"/api/files/download/{fidA}", headers=ha)
    record("P1 download", {"method": "GET", "url": "/api/files/download/{id}"}, r.status_code,
           {"bytes": len(r.content), "ctype": r.headers.get("content-type")}, "round-trip")

    # ---------- P2 error mapping ----------
    r = c.post("/api/research/ask", json={"file_id": fidA, "question": "x"})
    record("P2 unauth 401", {"method": "POST", "url": "/api/research/ask (no token)"}, r.status_code, r.json(), "no Authorization")

    r = c.post("/api/research/ask", json={"file_id": "nonexistent-id-123", "question": "x"}, headers=ha)
    record("P2 file_id sampah", {"method": "POST", "url": "/api/research/ask"}, r.status_code, r.json(), "expect 404")

    r = upload(c, hb, "doc-b.md", f"# Doc B\n\n{SECRET_B} private content user B only.")
    fidB = r.json()["file_id"]
    r = c.post("/api/research/ask", json={"file_id": fidB, "question": "what is inside?"}, headers=ha)
    j = r.json()
    leaked = SECRET_B in json.dumps(j)
    record("P2/P3 file B dari akun A", {"method": "POST", "url": "/api/research/ask"}, r.status_code, j,
           f"expect 404; leak_secret={leaked}")

    r = c.post("/api/research/ask", json={"file_id": fidA, "question": ""}, headers=ha)
    record("P2 question kosong", {"method": "POST", "url": "/api/research/ask"}, r.status_code, r.json(), "expect 4xx")

    r = c.post("/api/research/ask", json={"file_id": fidA, "question": "q" * 10000}, headers=ha)
    record("P2 question 10k chars", {"method": "POST", "url": "/api/research/ask"}, r.status_code, r.json(), "expect 4xx")

    r = upload(c, ha, "evil.exe", b"MZ binary")
    record("P2 upload .exe ditolak", {"method": "POST", "url": "/api/files/upload"}, r.status_code, r.json(), "expect 400")

    r = upload(c, ha, "img.png", b"\x89PNG not really", ctype="image/png")
    fidPng = r.json().get("file_id")
    if fidPng:
        r2 = c.post("/api/research/ask", json={"file_id": fidPng, "question": "what?"}, headers=ha)
        record("P2 ask kind image", {"method": "POST", "url": "/api/research/ask"}, r2.status_code, r2.json(), "expect 400 (kind not supported)")
    else:
        record("P2 ask kind image", {"method": "POST", "url": "/api/research/ask"}, r.status_code, r.json(), "png upload failed?")

    # ask after (simulated) deletion: upload then remove row via cleanup won't drop fresh files (TTL clamp) — use a bogus-but-valid-uuid file_id
    r = c.post("/api/research/ask", json={"file_id": str(uuid.uuid4()), "question": "gone?"}, headers=ha)
    record("P2 ask file terhapus (uuid valid, tidak ada)", {"method": "POST", "url": "/api/research/ask"}, r.status_code, r.json(), "expect 404")

    # cleanup endpoint
    r = c.post("/api/files/cleanup?ttl_hours=0", headers=ha)
    record("P2 cleanup ttl=0 clamp", {"method": "POST", "url": "/api/files/cleanup"}, r.status_code, r.json(), "audit T1: expect no fresh deletion")

    # ---------- P4 perf doc besar ----------
    big = "# Big 50-page doc\n\n" + "\n\n".join(
        f"## Page {p}\n\n" + ("PARAGRAPH about statistical inference, regression models and bias correction. " * 50)
        for p in range(50)
    )
    t0 = time.time()
    r = upload(c, ha, "big.md", big)
    fidBig = r.json()["file_id"]
    t1 = time.time()
    r = c.post("/api/research/ask", json={"file_id": fidBig, "question": "regression models bias?"}, headers=ha)
    t2 = time.time()
    record("P4 ask doc besar", {"method": "POST", "url": "/api/research/ask"}, r.status_code,
           {"answer_len": len(r.json().get("answer", "")), "mode": r.json().get("mode"),
            "n_cit": len(r.json().get("citations", [])), "doc_bytes": len(big)},
           f"upload={t1-t0:.2f}s ask={t2-t1:.2f}s (<30s)")

    # ---------- P6 20 ask beruntun ----------
    codes = []
    t0 = time.time()
    for i in range(20):
        r = c.post("/api/research/ask", json={"file_id": fidBig, "question": f"question {i} about inference?"}, headers=ha)
        codes.append(r.status_code)
    dt = time.time() - t0
    record("P6 20 ask beruntun", {"method": "POST", "url": "/api/research/ask x20"},
           codes[0] if codes else 0, {"codes": codes}, f"total={dt:.1f}s avg={dt/20:.2f}s")

    # ---------- P5 no-spending ----------
    r = c.get("/api/research/ask", headers=ha)
    record("P5 GET ask (method check)", {"method": "GET", "url": "/api/research/ask"}, r.status_code, r.json(), "405 expected")

out = "/Users/khalisalfaruq/Documents/project_tunedintech.com/Studex/.lead/wave5/scripts/api_test_f4_results.json"
with open(out, "w") as f:
    json.dump(results, f, indent=2)
print("saved", out)
