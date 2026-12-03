# W20 debug 7: login dari halaman /login — 401. Bandingkan login via API langsung
# dengan kredensial SAMA yang barusignup sukses di browser (dbg6).
import json, urllib.request, urllib.error

BE = "http://127.0.0.1:8299"
EMAIL = "w20dbg-43637b@example.com"  # dari dbg6 (signup 201)
PW = "password1234"

req = urllib.request.Request(
    f"{BE}/api/auth/login",
    data=json.dumps({"email": EMAIL, "password": PW}).encode(),
    headers={"Content-Type": "application/json"},
)
try:
    r = json.load(urllib.request.urlopen(req))
    print("login OK, token len:", len(r["token"]))
except urllib.error.HTTPError as e:
    print("login FAIL", e.code, e.read()[:200].decode())
