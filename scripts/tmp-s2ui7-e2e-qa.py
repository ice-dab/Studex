# E2E QA s2ui7: signup user, buat workspace+project+source venue, verifikasi field is_doaj/venue_h_index lewat GET sources.
import json, time, urllib.request, urllib.error

BASE = "http://127.0.0.1:8610"

def call(path, method="GET", body=None, token=None):
    req = urllib.request.Request(BASE + path, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    data = json.dumps(body).encode() if body is not None else None
    try:
        with urllib.request.urlopen(req, data=data) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")

email = f"s2ui7fe-{int(time.time())}@qa.test"
st, out = call("/api/auth/signup", "POST", {"email": email, "password": "password123", "name": "QA s2ui7 FE"})
print("signup:", st)
if st not in (200, 201):
    print(out)
    raise SystemExit(1)
token = out.get("token") or out.get("access_token")

st, ws = call("/api/workspaces", "POST", {"name": "WS s2ui7 FE QA"}, token=token)
print("workspace:", st)
wid = ws.get("id") if isinstance(ws, dict) else None
print("wid:", wid)

st, proj = call(f"/api/workspaces/{wid}/projects", "POST", {"name": "P s2ui7"}, token=token)
print("project:", st)
pid = proj.get("id") if isinstance(proj, dict) else None
print("pid:", pid)

# simpan paper (endpoint simpan paper dari /search results -> project sources)
# cek dulu endpoint: POST /api/workspaces/{wid}/projects/{pid}/sources (pola saveResult)
paper = {
    "title": "QA paper DOAJ",
    "authors": ["A. One"],
    "year": 2024,
    "doi": "10.1/qa",
    "source_url": "https://example.com/qa",
    "journal": "QA Journal of Testing",
    "abstract": "abstract qa",
    "citation_count": 5,
    "is_doaj": True,
    "venue_h_index": 60,
    "credibility": 80,
}
st, out = call(f"/api/workspaces/{wid}/projects/{pid}/sources", "POST", paper, token=token)
print("save paper:", st, str(out)[:200])

st, srcs = call(f"/api/workspaces/{wid}/sources", token=token)
print("get sources:", st)
if isinstance(srcs, dict) and "sources" in srcs:
    for s in srcs["sources"]:
        print("  source:", s.get("title"), "| is_doaj:", s.get("is_doaj"), "| venue_h_index:", s.get("venue_h_index"))
else:
    print(str(srcs)[:300])
