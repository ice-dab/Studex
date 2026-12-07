"""SA-04: SSRF guard di POST /api/files/save-paper."""
from __future__ import annotations

import socket

import pytest


def _setup(c, url: str):
    r = c.post("/api/auth/signup", json={"email": "ssrf@example.com", "password": "password123"})
    assert r.status_code == 201, r.text
    body = r.json()
    from app.db import ResearchTopic, SessionLocal, TopicJournal

    db = SessionLocal()
    t = ResearchTopic(user_id=body["user_id"], title="t")
    db.add(t)
    db.flush()
    j = TopicJournal(topic_id=t.id, title="Evil paper", source_url=url)
    db.add(j)
    db.commit()
    pid = j.id
    db.close()
    return {"Authorization": f"Bearer {body['token']}"}, pid


class _NoNet:
    def __init__(self, **kw):
        raise AssertionError("httpx must not be called for a blocked URL")


@pytest.mark.parametrize("url", [
    "https://127.0.0.1/paper.pdf",
    "https://169.254.169.254/latest/meta-data/paper.pdf",
    "https://[::1]/paper.pdf",
    "https://10.0.0.5/paper.pdf",
    "http://example.org/paper.pdf",  # bukan https
])
def test_blocked_urls_rejected(make_client, monkeypatch, url):
    c = make_client()
    import app.pdfstudio as pdf_mod

    monkeypatch.setattr(pdf_mod.httpx, "Client", _NoNet)
    h, pid = _setup(c, url)
    r = c.post("/api/files/save-paper", json={"paper_id": pid}, headers=h)
    assert r.status_code == 400, (url, r.status_code, r.text)


def test_hostname_resolving_to_private_rejected(make_client, monkeypatch):
    c = make_client()
    import app.pdfstudio as pdf_mod

    monkeypatch.setattr(pdf_mod.httpx, "Client", _NoNet)
    monkeypatch.setattr(socket, "getaddrinfo",
                        lambda *a, **k: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("169.254.169.254", 443))])
    h, pid = _setup(c, "https://metadata.evil.example/paper.pdf")
    r = c.post("/api/files/save-paper", json={"paper_id": pid}, headers=h)
    assert r.status_code == 400, r.text


def _public_dns(monkeypatch):
    monkeypatch.setattr(socket, "getaddrinfo",
                        lambda *a, **k: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))])


class _Resp:
    def __init__(self, status=200, headers=None, chunks=(b"%PDF-1.4 tiny",)):
        self.status_code = status
        self.headers = headers or {"content-type": "application/pdf"}
        self._chunks = chunks
        self.is_redirect = status in (301, 302, 303, 307, 308)

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError("http error")

    def iter_bytes(self):
        yield from self._chunks

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _fake_client(responses, seen):
    class FakeClient:
        def __init__(self, **kw):
            assert kw.get("follow_redirects") is False

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def stream(self, method, url, **kw):
            # M8b-3 S1 fix (RUN_ID 0d48c6a2): F1 pin — produksi kirim
            # headers/ekstensi + URL host = IP pin (93.184.216.34 dari
            # _public_dns), path/host asli tetap terlihat di Host header.
            seen.append(url)
            return responses.pop(0)

    return FakeClient


def test_redirect_to_other_host_rejected(make_client, monkeypatch):
    c = make_client()
    import app.pdfstudio as pdf_mod

    _public_dns(monkeypatch)
    seen: list[str] = []
    monkeypatch.setattr(pdf_mod.httpx, "Client", _fake_client(
        [_Resp(302, {"location": "https://169.254.169.254/latest/meta-data/"})], seen))
    h, pid = _setup(c, "https://papers.example.org/a.pdf")
    r = c.post("/api/files/save-paper", json={"paper_id": pid}, headers=h)
    assert r.status_code == 400, r.text
    # F1 pin: host URL request = IP pin, bukan hostname
    assert seen == ["https://93.184.216.34/a.pdf"], seen


def test_same_host_redirect_ok_and_size_cap(make_client, monkeypatch):
    c = make_client()
    import app.pdfstudio as pdf_mod

    _public_dns(monkeypatch)
    seen: list[str] = []
    monkeypatch.setattr(pdf_mod.httpx, "Client", _fake_client(
        [_Resp(302, {"location": "/b.pdf"}), _Resp()], seen))
    h, pid = _setup(c, "https://papers.example.org/a.pdf")
    r = c.post("/api/files/save-paper", json={"paper_id": pid}, headers=h)
    assert r.status_code == 201 and r.json()["kind"] == "pdf", r.text
    # F1 pin: host URL request = IP pin, path tetap
    assert seen == ["https://93.184.216.34/a.pdf", "https://93.184.216.34/b.pdf"], seen

    monkeypatch.setattr(pdf_mod, "MAX_PAPER_BYTES", 10)
    monkeypatch.setattr(pdf_mod.httpx, "Client", _fake_client(
        [_Resp(chunks=(b"%PDF-" + b"x" * 8, b"y" * 8))], []))
    r = c.post("/api/files/save-paper", json={"paper_id": pid}, headers=h)
    assert r.status_code == 413, r.text
