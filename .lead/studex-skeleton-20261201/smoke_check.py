# Lead re-verification of backend stub endpoints (RUN_ID studex-skeleton-20261201)
from fastapi.testclient import TestClient
from app.main import app

c = TestClient(app)
h = c.get("/api/health")
print("health:", h.status_code, h.json())
assert h.status_code == 200 and h.json()["status"] == "ok"

r = c.post("/api/search", json={"query": "machine learning in education"})
body = r.json()
print("search:", r.status_code, "results:", len(body["results"]))
assert r.status_code == 200 and len(body["results"]) >= 2

paper = body["results"][0]
cr = c.post("/api/credibility", json=paper)
cb = cr.json()
print("credibility:", cr.status_code, "score:", cb["score"], "keys:", sorted(cb.keys()))
assert cr.status_code == 200 and "score" in cb and "reasons" in cb

e = c.get("/api/export?format=md")
eb = e.json()
print("export md:", e.status_code, "filename:", eb["filename"], len(eb["content"]), "chars")
assert e.status_code == 200 and eb["filename"].endswith(".md") and "# Studex" in eb["content"]

p = c.get("/api/export?format=pdf")
print("export pdf:", p.status_code)
assert p.status_code in (200, 501)
print("LEAD-SMOKE: ALL PASS")
