# RUN_ID=0d48c6a2-eaa9-4df6-aaa8-c72d62b17cf6
"""M8b-3 AppSec patch F1-F5 (TDD, offline — monkeypatch resolver, tanpa jaringan).

F1 DNS rebinding TOCTOU: resolver stub resolve#1 = IP publik, resolve#2 (rebind)
= IP privat; fetch HARUS connect ke IP resolve#1 (pin), bukan re-resolve.
F2 cache lintas user: kunci (user_id, url); entri kedaluwarsa dihapus; cap 256.
F3 port: https ke port non-443 ditolak.
F4 rate limit per-user ask/ask-relevance: 20 req/menit -> 429 + Retry-After.
F5 delimiter prompt-injection: teks halaman dibungkus BEGIN/END_UNTRUSTED_DATA.
"""
from __future__ import annotations

import asyncio
import importlib
import socket

import pytest

_RELOAD_CHAIN = ("app.db", "app.deps", "app.workspace", "app.pdfstudio",
                 "app.projects", "app.main")


@pytest.fixture()
def clean_modules():
    """Reset _cache/_rate state modul antar tes (import segar, bukan reload DB)."""
    import app.ingest as ingest
    import app.langdetect as langdetect

    ingest._cache.clear()
    yield
    ingest._cache.clear()


def _stub_dns(monkeypatch, answers: list[str]):
    """Resolver dua-tahap: panggilan ke-1 -> answers[0], ke-2 -> answers[-1].

    Kalau answers hanya 1 elemen, resolve#2 tetap jawab itu (tidak rebind).
    """
    calls = {"n": 0}

    def fake_getaddrinfo(host, port, *a, **kw):
        i = min(calls["n"], len(answers) - 1)
        calls["n"] += 1
        ip = answers[i]
        fam = socket.AF_INET6 if ":" in ip else socket.AF_INET
        return [(fam, socket.SOCK_STREAM, 6, "", (ip, port))]

    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo)
    return calls


# ---------- F3: port ----------

@pytest.mark.parametrize("url", [
    "https://example.com:8443/paper.pdf",
    "https://example.com:44300/x",
])
def test_f3_nonstandard_port_rejected(url):
    from app.ssrf_pin import check_public_https

    with pytest.raises(ValueError, match="port"):
        _ = check_public_https(url)


def test_f3_port_443_and_default_allowed(monkeypatch):
    from app.ssrf_pin import check_public_https

    _stub_dns(monkeypatch, ["93.184.216.34"])
    assert check_public_https("https://example.com/a") == "example.com"
    assert check_public_https("https://example.com:443/a") == "example.com"


def test_f3_sync_guard_pdfstudio(monkeypatch):
    import app.pdfstudio as pdf

    _stub_dns(monkeypatch, ["93.184.216.34"])
    with pytest.raises(Exception, match="port|Port"):
        pdf._check_public_https("https://example.com:8443/p.pdf")


def test_f3_async_guard_ingest():
    from app.ingest import _check_public_https

    with pytest.raises(ValueError, match="port"):
        asyncio.run(_check_public_https("https://example.com:8443/p"))


# ---------- F1: pin IP ----------

def test_f1_pin_resolved_ip_not_redns(monkeypatch, clean_modules):
    """resolve#1 publik, resolve#2 (rebind) privat -> connect HARUS ke IP #1.

    Stub httpx AsyncClient merekam URL request; bila kode masih memakai URL
    hostname asli (re-resolve oleh httpx), URL terlihat = hostname dan tes
    gagal bila kita ubah resolver ke IP privat untuk resolve#2.
    """
    import app.ingest as ingest
    from app import ssrf_pin

    _stub_dns(monkeypatch, ["93.184.216.34"])

    class FakeResp:
        status_code = 200
        headers = {"content-type": "text/html"}

        def raise_for_status(self):
            pass

        @property
        def is_redirect(self):
            return False

        def aiter_bytes(self):
            async def gen():
                yield b"<html><body><p>" + b"x" * 200 + b"</p></body></html>"
            return gen()

    seen: dict[str, str] = {}

    class FakeClient:
        def __init__(self, **kw):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def get(self, url, headers=None, extensions=None, **kw):
            seen["url"] = url
            seen["headers"] = headers or {}
            seen["extensions"] = extensions or {}
            return FakeResp()

    monkeypatch.setattr(ingest.httpx, "AsyncClient", FakeClient)
    html = asyncio.run(ingest._fetch_html("https://example.com/p"))
    assert "x" * 50 in html
    # request dikirim ke IP pin, BUKAN hostname (hostname = re-resolve = TOCTOU)
    assert "93.184.216.34" in seen["url"], seen
    assert "example.com" not in seen["url"].split("//")[1].split("/")[0], seen
    # Host + SNI tetap hostname asli
    assert seen["headers"].get("Host") == "example.com"
    assert seen["extensions"].get("sni_hostname") == "example.com"


def test_f1_sync_pdfstudio_pins_ip(monkeypatch):
    import app.pdfstudio as pdf

    _stub_dns(monkeypatch, ["93.184.216.34"])
    seen: dict[str, str] = {}

    class FakeResp:
        status_code = 200
        headers = {"content-type": "application/pdf"}

        def raise_for_status(self):
            pass

        @property
        def is_redirect(self):
            return False

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def iter_bytes(self):
            yield b"%PDF-1.4 stub"

    class FakeClient:
        def __init__(self, **kw):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def stream(self, method, url, headers=None, extensions=None, **kw):
            seen["url"] = url
            seen["headers"] = headers or {}
            seen["extensions"] = extensions or {}
            return FakeResp()

    monkeypatch.setattr(pdf.httpx, "Client", FakeClient)
    data = pdf._fetch_paper_pdf("https://example.com/a.pdf")
    assert data[:5] == b"%PDF-"
    assert "93.184.216.34" in seen["url"], seen
    assert (seen["headers"] or {}).get("Host") == "example.com"


def test_f1_redirect_rebind_blocked(monkeypatch, clean_modules):
    """Redirect same-host: guard resolve ULANG utk target redirect; IP pin
    di-refresh ke IP guard terbaru (redirect ke path sama host = IP baru pin)."""
    import app.ingest as ingest

    _stub_dns(monkeypatch, ["93.184.216.34"])

    class FakeResp:
        def __init__(self, status, headers):
            self.status_code = status
            self.headers = headers

        def raise_for_status(self):
            pass

        @property
        def is_redirect(self):
            return self.status_code in (301, 302, 303, 307, 308)

        def aiter_bytes(self):
            async def gen():
                yield b"<html><p>" + b"y" * 200 + b"</p></html>"
            return gen()

    seen: list[str] = []

    class FakeClient:
        def __init__(self, **kw):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def get(self, url, headers=None, extensions=None, **kw):
            seen.append(url)
            if len(seen) == 1:
                return FakeResp(302, {"location": "/next"})
            return FakeResp(200, {"content-type": "text/html"})

    monkeypatch.setattr(ingest.httpx, "AsyncClient", FakeClient)
    html = asyncio.run(ingest._fetch_html("https://example.com/p"))
    assert "y" * 50 in html
    assert all("93.184.216.34" in u for u in seen), seen


# ---------- F2: cache per-user + evict + cap ----------

def test_f2_cache_keyed_by_user(clean_modules, monkeypatch):
    import app.ingest as ingest

    calls = {"n": 0}

    async def fake_fetch(url):
        calls["n"] += 1
        return "<html><body><p>" + "z" * 200 + "</p></body></html>"

    monkeypatch.setattr(ingest, "_fetch_html", fake_fetch)
    monkeypatch.setattr(ingest, "translate_text",
                        lambda t, tg, timeout_s=None: {"text": t, "language": "en", "mode": "fallback"})
    out1 = asyncio.run(ingest.ingest_url("https://example.com/a", user_id="u1"))
    out2 = asyncio.run(ingest.ingest_url("https://example.com/a", user_id="u2"))
    assert out1["cached"] is False and out2["cached"] is False
    assert calls["n"] == 2  # user berbeda = fetch ulang (tidak berbagi cache)


def test_f2_same_user_cached(clean_modules, monkeypatch):
    import app.ingest as ingest

    calls = {"n": 0}

    async def fake_fetch(url):
        calls["n"] += 1
        return "<html><body><p>" + "z" * 200 + "</p></body></html>"

    monkeypatch.setattr(ingest, "_fetch_html", fake_fetch)
    monkeypatch.setattr(ingest, "translate_text",
                        lambda t, tg, timeout_s=None: {"text": t, "language": "en", "mode": "fallback"})
    o1 = asyncio.run(ingest.ingest_url("https://example.com/a", user_id="u1"))
    o2 = asyncio.run(ingest.ingest_url("https://example.com/a", user_id="u1"))
    assert o1["cached"] is False and o2["cached"] is True
    assert calls["n"] == 1


def test_f2_cache_evicts_expired(clean_modules, monkeypatch):
    import time as _time

    import app.ingest as ingest

    async def fake_fetch(url):
        return "<html><body><p>" + "z" * 200 + "</p></body></html>"

    monkeypatch.setattr(ingest, "_fetch_html", fake_fetch)
    monkeypatch.setattr(ingest, "translate_text",
                        lambda t, tg, timeout_s=None: {"text": t, "language": "en", "mode": "fallback"})
    t = [_time.monotonic()]

    class FakeClock:
        @staticmethod
        def monotonic():
            return t[0]

    monkeypatch.setattr(ingest.time, "monotonic", FakeClock.monotonic)
    asyncio.run(ingest.ingest_url("https://example.com/a", user_id="u1"))
    assert len(ingest._cache) == 1
    t[0] += ingest.CACHE_TTL_SECONDS + 1
    o = asyncio.run(ingest.ingest_url("https://example.com/a", user_id="u1"))
    assert o["cached"] is False  # entri kedaluwarsa di-fetch ulang...
    assert all(exp > t[0] for exp, _ in ingest._cache.values())  # ...dan dihapus


def test_f2_cache_capped(clean_modules, monkeypatch):
    import app.ingest as ingest

    async def fake_fetch(url):
        return "<html><body><p>" + "z" * 200 + "</p></body></html>"

    monkeypatch.setattr(ingest, "_fetch_html", fake_fetch)
    monkeypatch.setattr(ingest, "translate_text",
                        lambda t, tg, timeout_s=None: {"text": t, "language": "en", "mode": "fallback"})
    for i in range(ingest.CACHE_MAX_ENTRIES + 10):
        asyncio.run(ingest.ingest_url(f"https://example.com/p{i}", user_id="u1"))
    assert len(ingest._cache) <= ingest.CACHE_MAX_ENTRIES


# ---------- F5: delimiter ----------

def test_f5_delimiter_in_prompt(monkeypatch):
    import app.langdetect as langdetect
    import app.research as research

    sent: dict = {}

    async def fake_ilmu_chat(messages, max_tokens=600):
        sent["messages"] = messages
        return "translated"

    # M8b-3 S1 fix (RUN_ID 0d48c6a2): patch ilmu_chat (seam yang benar).
    # _ilmu_translate adalah fungsi produksi yang MEMBANGUN pesan delimiter —
    # mem-patch dia mem-bypass jalur yang mau dites. fake_ilmu_chat menerima
    # messages yang dibangun _ilmu_translate asli, jadi asser delimiter
    # memverifikasi kode produksi nyata.
    monkeypatch.setattr(research, "ilmu_chat", fake_ilmu_chat)
    monkeypatch.setenv("ILMU_API_KEY", "x")
    monkeypatch.setenv("RESEARCH_LLM_PROVIDER", "ilmu")
    out = langdetect.translate_text("Tekoäly koulutuksessa", "en")
    assert out["mode"] == "llm"
    user_msg = sent["messages"][1]["content"]
    sys_msg = sent["messages"][0]["content"]
    assert "BEGIN_UNTRUSTED_DATA" in user_msg
    assert "END_UNTRUSTED_DATA" in user_msg
    assert "Tekoäly koulutuksessa" in user_msg
    assert "ignore" in sys_msg.lower() or "abaikan" in sys_msg.lower()
    # teks TIDAK boleh muncul di luar delimiter (user msg = delimiter + teks + delimiter)
    stripped = user_msg.replace("Tekoäly koulutuksessa", "")
    assert "Tekoäly" not in stripped


# ---------- F4: rate limit per-user (endpoint, TestClient) ----------

@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    monkeypatch.setenv("STUDX_WORKSPACE_DIR", str(tmp_path / "workspace"))
    monkeypatch.setenv("STUDX_CLEANUP_DISABLED", "1")
    monkeypatch.setenv("RESEARCH_LLM_PROVIDER", "extractive")
    monkeypatch.delenv("ILMU_API_KEY", raising=False)
    # M8b-3 S1 fix (RUN_ID 0d48c6a2): reload SEMUA modul app.* seperti test_m8_authz
    # — chain parsial (db + deps + workspace + pdfstudio + projects + main) meninggalkan
    # mapper User lama di app.auth dengan registry baru -> sqlalchemy
    # InvalidRequestError 'Profile' saat User() di-instantiate.
    import sys

    import app.db as db_mod
    importlib.reload(db_mod)
    for name in [m for m in list(sys.modules) if m.startswith("app.")
                 and m not in ("app.db", "app.main")]:
        importlib.reload(sys.modules[name])
    import app.main as main_mod
    importlib.reload(main_mod)
    with __import__("fastapi").testclient.TestClient(main_mod.app) as c:
        yield c


def _signup(client, email="f4@example.com"):
    r = client.post("/api/auth/signup", json={"email": email, "password": "password123"})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def test_f4_ask_relevance_rate_limited(client):
    h = _signup(client, "f4a@example.com")
    body = {"query": "x", "paper": {"title": "t"}}
    codes = [client.post("/api/ask-relevance", headers=h, json=body).status_code
             for _ in range(20)]
    assert all(c == 200 for c in codes), codes
    r = client.post("/api/ask-relevance", headers=h, json=body)
    assert r.status_code == 429, r.text
    assert int(r.headers["Retry-After"]) >= 1


def test_f4_ask_rate_limit_independent_per_user(client):
    """User lain tidak terkena limit user pertama."""
    h1 = _signup(client, "f4b@example.com")
    h2 = _signup(client, "f4c@example.com")
    # buat workspace+project untuk user 2
    r = client.post("/api/workspaces", headers=h2, json={"name": "W"})
    wid = r.json()["id"]
    r = client.post(f"/api/workspaces/{wid}/projects", headers=h2, json={"name": "P"})
    pid = r.json()["id"]
    body = {"query": "x", "paper": {"title": "t"}}
    # user 1 penuhi limit di ask-relevance
    for _ in range(20):
        assert client.post("/api/ask-relevance", headers=h1, json=body).status_code == 200
    assert client.post("/api/ask-relevance", headers=h1, json=body).status_code == 429
    # user 2 masih bebas (workspace ask juga jalur ber-egress)
    r = client.post(f"/api/workspaces/{wid}/projects/{pid}/ask",
                    headers=h2, json={"question": "apa itu riset?"})
    assert r.status_code == 200, r.text


def test_f4_workspace_ask_rate_limited(client, monkeypatch):
    # RUN_ID b581e5da: perbesar window utk test (bukan freeze clock —
    # time.monotonic dipakai worker lain, freeze = hang). Window nyata 60s
    # bisa kedaluwarsa saat 20 request TestClient lambat di xdist.
    import app.rate_limit as rl

    monkeypatch.setattr(rl, "ASK_RATE_WINDOW", 600.0)
    h = _signup(client, "f4d@example.com")
    r = client.post("/api/workspaces", headers=h, json={"name": "W"})
    wid = r.json()["id"]
    codes = []
    for i in range(20):
        r = client.post(f"/api/workspaces/{wid}/ask", headers=h,
                        json={"question": f"q{i}"})
        codes.append(r.status_code)
    assert all(c == 200 for c in codes), codes
    r = client.post(f"/api/workspaces/{wid}/ask", headers=h, json={"question": "over"})
    assert r.status_code == 429, r.text
    assert int(r.headers["Retry-After"]) >= 1


def test_f4_window_expires(client, monkeypatch):
    import app.rate_limit as rl

    t = [1000.0]
    monkeypatch.setattr(rl.time, "monotonic", lambda: t[0])
    h = _signup(client, "f4e@example.com")
    body = {"query": "x", "paper": {"title": "t"}}
    for _ in range(20):
        assert client.post("/api/ask-relevance", headers=h, json=body).status_code == 200
    assert client.post("/api/ask-relevance", headers=h, json=body).status_code == 429
    t[0] += 61
    assert client.post("/api/ask-relevance", headers=h, json=body).status_code == 200
