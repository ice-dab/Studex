# W20 debug: /api/dashboard langsung dengan token signup (tanpa browser)
import json, urllib.request, urllib.error, uuid

BE = "http://127.0.0.1:8299"
EMAIL = f"w20dbg-{uuid.uuid4().hex[:6]}@example.com"
PW = "password1234"

req = urllib.request.Request(f"{BE}/api/auth/signup", data=json.dumps({"email": EMAIL, "password": PW}).encode(), headers={"Content-Type": "application/json"})
tok = json.load(urllib.request.urlopen(req))["token"]
req2 = urllib.request.Request(f"{BE}/api/dashboard", headers={"Authorization": f"Bearer {tok}"})
try:
    d = json.load(urllib.request.urlopen(req2))
    print("dashboard OK keys:", list(d.keys()))
    print("user:", d.get("user"))
except urllib.error.HTTPError as e:
    print("dashboard FAIL", e.code, e.read()[:300].decode())
