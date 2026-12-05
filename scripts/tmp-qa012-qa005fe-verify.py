"""QA-012 + QA-005-FE verification: csp-report hardening + middleware 307 (local only).

FE :3987 (next start). Backend tidak dibutuhkan (route handler murni).
Uji: oversize->413, forged log impossible (server log diperiksa manual),
rate limit ->429, valid ->204; middleware: rute protected tanpa cookie -> 307.
"""
import httpx, os, json, sys

B = "http://127.0.0.1:3987"
out = {}

def post(name, **kw):
    try:
        r = httpx.post(B + "/api/csp-report", timeout=60, **kw)
        out[name] = r.status_code
    except Exception as e:
        out[name] = f"ERR {e}"

post("valid_json", json={"csp-report": {"blocked-uri": "inline", "violated-directive": "script-src"}},
     headers={"content-type": "application/csp-report"})
post("malformed", content=b"{not json", headers={"content-type": "application/csp-report"})
post("empty", content=b"")
post("log_injection", content=b'{"a":"x"}\n[csp-report] FORGED ENTRY {"blocked-uri":"fake"}')
post("oversize_70KB", content=b"A" * (70 * 1024))
post("oversize_5MB", content=b"A" * 5_000_000)

# rate limit: 25 rapid valid posts
codes = [httpx.post(B + "/api/csp-report", content=b"{}", timeout=60).status_code for _ in range(25)]
out["rate_limit_codes"] = codes
out["rate_limited_429_seen"] = 429 in codes

# middleware 307 for protected routes without session cookie
out["307_checks"] = {
    p: httpx.get(B + p, timeout=60, follow_redirects=False).status_code
    for p in ["/dashboard", "/settings", "/workspace", "/library", "/history"]
}
# public + api must NOT redirect
out["public_200"] = {p: httpx.get(B + p, timeout=60, follow_redirects=False).status_code for p in ["/login", "/signup", "/terms"]}

os.makedirs("evidence/round-2", exist_ok=True)
json.dump(out, open("evidence/round-2/qa012-qa005fe-local.json", "w"), indent=1)
print(json.dumps(out, indent=1))
