# QA s2ui7: login user QA tadi + research/run? Tidak — research/run live search.
# Login user QA, print token utk session browser (auth legacy localStorage).
import json, time, urllib.request

BASE = "http://127.0.0.1:8610"
email = None
try:
    with open("/tmp/s2ui7-qa-email.txt") as f:
        email = f.read().strip()
except FileNotFoundError:
    email = f"s2ui7fe-{int(time.time())}@qa.test"
    with open("/tmp/s2ui7-qa-email.txt", "w") as f:
        f.write(email)

req = urllib.request.Request(BASE + "/api/auth/signup", method="POST",
                             data=json.dumps({"email": email, "password": "password123", "name": "QA s2ui7 FE"}).encode(),
                             headers={"Content-Type": "application/json"})
try:
    with urllib.request.urlopen(req) as r:
        out = json.loads(r.read())
except urllib.error.HTTPError as e:
    # mungkin sudah ada -> login
    req = urllib.request.Request(BASE + "/api/auth/login", method="POST",
                                 data=json.dumps({"email": email, "password": "password123"}).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        out = json.loads(r.read())
print("EMAIL:", email)
print("TOKEN:", out.get("token") or out.get("access_token"))
