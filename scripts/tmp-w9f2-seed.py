# RUN_ID=2241c320-c984-4a76-b131-1e50964fba31 — seed user untuk probe (backend QA 8231)
import json, urllib.request

def api(path, method="GET", body=None, token=None):
    req = urllib.request.Request(f"http://localhost:8231{path}",
        data=json.dumps(body).encode() if body is not None else None, method=method)
    if body is not None:
        req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())

tok = api("/api/auth/signup", "POST", {
    "email": "w9f2b@example.com", "password": "password123", "name": "Rani Kusuma"})["token"]
ws = api("/api/workspaces", "POST", {"name": "Social Computing thesis"}, tok)["id"]
api(f"/api/workspaces/{ws}", "PATCH", {"type": "Thesis"}, tok)
for i in range(6):
    api(f"/api/workspaces/{ws}/projects", "POST", {"name": f"Project {i}"}, tok)
open("scripts/tmp-w9f2-token.txt", "w").write(tok)
print("token saved, ws:", ws)
